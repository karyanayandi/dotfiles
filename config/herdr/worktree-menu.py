#!/usr/bin/env python3
import json
import os
from hashlib import sha256
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote


class Cancelled(Exception):
    pass


def run(*args, capture=False):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE if capture else None).stdout


def inventory(*args):
    data = json.loads(run(*args, capture=True))
    if not isinstance(data, dict) or 'error' in data:
        raise ValueError(str(data))
    return data


def git(path, *args, capture=False):
    return run('git', '-C', path, *args, capture=capture)


def terminal_choose(prompt, rows, *, guard=None):
    if not rows:
        raise ValueError('No matching choices.')
    env = {key: value for key, value in os.environ.items()
           if key not in ('FZF_DEFAULT_OPTS', 'FZF_DEFAULT_OPTS_FILE')}
    result = subprocess.run(['fzf', '--read0', '--print0', '--no-multi', '--layout=reverse',
                             '--prompt', f'{prompt}> '], input=os.fsencode('\0'.join(rows) + '\0'),
                            stdout=subprocess.PIPE, env=env)
    if result.returncode in (1, 130):
        raise Cancelled
    result.check_returncode()
    return rows[os.fsdecode(result.stdout[:-1])]


def terminal_query(prompt):
    env = {key: value for key, value in os.environ.items()
           if key not in ('FZF_DEFAULT_OPTS', 'FZF_DEFAULT_OPTS_FILE')}
    result = subprocess.run(['fzf', '--print-query', '--layout=reverse', '--prompt', f'{prompt}> '],
                            input=b'', stdout=subprocess.PIPE, env=env)
    if result.returncode not in (0, 1, 130):
        result.check_returncode()
    if result.returncode == 130 or not result.stdout.strip():
        raise Cancelled
    return os.fsdecode(result.stdout.rstrip(b'\n'))


class Prompts:
    choose = staticmethod(terminal_choose)
    query = staticmethod(terminal_query)

    def confirm(self, prompt, label, guard=None):
        if self.choose(prompt, {'Cancel': False, label: True}, guard=guard) is False:
            raise Cancelled


class NeedAnswer(Exception):
    pass


class PopupPrompts(Prompts):
    def __init__(self, answers):
        self.answers = iter(answers)
        self.snapshot = []

    def ask(self, prompt, **field):
        data = json.dumps([self.snapshot, prompt, field], sort_keys=True).encode()
        token = sha256(data).hexdigest()
        answer = next(self.answers, None)
        if answer is None:
            raise NeedAnswer({'prompt': prompt, 'token': token, **field})
        if answer['token'] != token:
            raise ValueError('Git checkouts or menu choices changed. Start the action again.')
        return answer['value']

    def choose(self, prompt, rows, *, guard=None):
        if not rows:
            raise ValueError('No matching choices.')
        labels = list(rows)
        # Include the targets, not just their labels, in the choice token.
        self.snapshot.append([(label, str(rows[label])) for label in labels])
        return rows[self.ask(prompt, choices=labels, guard=guard)]

    def query(self, prompt, *, optional=False, multiline=False, value=''):
        answer = self.ask(prompt, input=True, optional=optional, multiline=multiline, value=value)
        if not optional and not answer.strip():
            raise ValueError(f'{prompt} is required.')
        return answer


def view_guard(view):
    if not view:
        return None
    return (view['id'], [(tab['id'], [term['terminal'] for term in tab['terminals']]) for tab in view['tabs']])


def worktrees(path):
    rows = {}
    for record in git(path, 'worktree', 'list', '--porcelain', '-z', capture=True).split(b'\0\0'):
        fields = dict(os.fsdecode(field).partition(' ')[::2] for field in record.split(b'\0') if field)
        if 'worktree' in fields:
            rows[Path(fields['worktree']).resolve()] = fields
    return rows


def pick_checkout(ui, prompt, rows):
    return ui.choose(prompt, {f"{fields.get('branch', '(detached)').removeprefix('refs/heads/')}  ·  {path}": path
                           for path, fields in rows.items()})


class Frontend:
    def __init__(self, kind):
        self.desktop = kind == 'desktop'
        if not self.desktop and (kind != 'cli' or not os.environ.get('HERDR_SOCKET_PATH')):
            raise ValueError('Start this menu from a local Herdr pane.')

    def cli(self, *args):
        return inventory('herdr', *args)['result']

    def app(self, *args):
        return inventory('herdr-app', 'do', *args)

    def spaces(self):
        return inventory('herdr-app', 'ls')['spaces']

    def views(self):
        if self.desktop:
            return [(Path(space['folder']).resolve(), space['id'], space) for space in self.spaces()
                    if space['machine'] is None and space['folder']]
        return [(Path(view['worktree']['checkout_path']), view['workspace_id'], view)
                for view in self.cli('workspace', 'list')['workspaces'] if view.get('worktree')]

    def view(self, path):
        matches = [(identity, view) for directory, identity, view in self.views() if directory == path]
        if len(matches) > 1:
            raise ValueError(f'More than one view uses {path}. Close the extra views first.')
        return matches[0] if matches else (None, None)

    def open(self, root, path, prompt=None):
        identity, view = self.view(path)
        if self.desktop:
            if not identity:
                name = root.name if path == root else f'{root.name}:{path.name}'
                self.app('space.new', '--folder', path, '--name', name)
                identity, view = self.view(path)
                if not identity:
                    raise ValueError(f'Checkout is ready, but no Desktop space opened for {path}.')
            if prompt is None:
                self.app('space.select', '--id', identity)
            else:
                self.app('tab.new', '--space', identity, '--folder', path, '--name', 'Pi',
                         '--argv', '["pi"]', '--task', prompt)
        elif prompt is not None:
            if identity:
                raise ValueError('Checkout is already open. Use its terminal to start Pi.')
            opened = self.cli('worktree', 'open', '--cwd', root, '--path', path, '--focus')
            pane = opened['root_pane']['pane_id']
            agent = f"worktree-{pane.replace(':', '-')}"
            self.cli('agent', 'start', agent, '--kind', 'pi', '--pane', pane)
            self.cli('agent', 'prompt', '--', agent, prompt)
        elif identity:
            self.cli('workspace', 'focus', identity)
        else:
            self.cli('worktree', 'open', '--cwd', root, '--path', path, '--focus')

    def focus_merge_destination(self, root, path):
        if path == root:
            projects = [space for space in self.spaces() if space['machine'] is None and space['name'] == root.name]
            if projects:
                terminals = inventory('hc', 'ls', '--json')['terminals']
                addresses = {terminal['address'] for terminal in terminals
                             if terminal['state'] == 'live' and terminal.get('cwd')
                             and Path(terminal['cwd']).resolve() == path}
                matches = [[tab for tab in space['tabs']
                            if any(term['terminal'] in addresses for term in tab['terminals'])]
                           for space in projects]
                verified = [tabs for tabs in matches if tabs]
                if len(verified) == 1:
                    tab = max(verified[0], key=lambda tab: tab['active'])
                    self.app('tab.select', '--id', tab['id'])
                    return
        self.open(root, path)

    def terminals(self, identity, view):
        if not identity:
            return []
        if self.desktop:
            return [inventory('hc', 'get', terminal['terminal'], '--json')
                    for tab in view['tabs']
                    for terminal in tab['terminals']]
        return [self.cli('pane', 'process-info', '--pane', pane['pane_id'])['process_info']
                for pane in self.cli('pane', 'list', '--workspace', identity)['panes']]

    def require_idle(self, identity, view, path):
        for terminal in self.terminals(identity, view):
            if self.desktop:
                foreground = terminal.get('foreground')
                cwd = terminal.get('cwd')
                idle = foreground is not None and foreground['pid'] == terminal.get('pid')
            else:
                foreground = terminal['foreground_processes']
                idle = len(foreground) == 1 and foreground[0]['pid'] == terminal['shell_pid']
                cwd = foreground[0]['cwd'] if idle else None
            if not idle or not cwd or not Path(cwd).resolve().is_relative_to(path):
                raise ValueError('View has an active program or a different directory. Close it first.')

    def close(self, path, identity):
        if not identity:
            return
        current, _ = self.view(path)
        if current != identity:
            raise ValueError('View changed. No view closed.')
        if self.desktop:
            self.app('space.close', '--id', identity, '--confirmed', 'true')
        else:
            self.cli('workspace', 'close', identity)


def checkout_status(path, *, include_ignored):
    ignored = ('--ignored=matching',) if include_ignored else ()
    return git(path, 'status', '--porcelain', '--untracked-files=all', *ignored,
               '--ignore-submodules=none', capture=True)


def require_clean(path, fields, *, removing):
    if not fields.get('branch', '').startswith('refs/heads/') or 'locked' in fields or 'prunable' in fields:
        raise ValueError(f'Checkout is locked, detached, or unavailable: {path}')
    if checkout_status(path, include_ignored=removing):
        raise ValueError(f'Checkout is not clean: {path}')
    for state in ('MERGE_HEAD', 'rebase-apply', 'rebase-merge', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'sequencer'):
        location = git(path, 'rev-parse', '--path-format=absolute', '--git-path', state, capture=True)
        if Path(os.fsdecode(location).rstrip('\n')).exists():
            raise ValueError(f'Git operation in progress: {path}')


def require_unchanged(root, path, fields, *, removing=True):
    if worktrees(root).get(path) != fields:
        raise ValueError(f'Checkout changed: {path}. Open the menu again.')
    require_clean(path, fields, removing=removing)


def retire(frontend, ui, root, path, fields, destination=None, *, approved=False):
    require_unchanged(root, path, fields, removing=destination is None)
    identity, view = frontend.view(path)
    frontend.require_idle(identity, view, path)
    guard = view_guard(view) if frontend.desktop else None
    if destination:
        base, base_fields = destination
        require_unchanged(root, base, base_fields, removing=False)
        label = base_fields['branch'].removeprefix('refs/heads/')
        keep_checkout = any(line.startswith(b'!! ') for line in checkout_status(path, include_ignored=True).split(b'\n'))
        if keep_checkout:
            close_view = ' and close its view' if identity else ''
            ui.confirm(f'{path.name} has ignored files. Merge into {label} without rebase{close_view}?',
                       'Merge and keep checkout', guard)
        else:
            ui.confirm(f'Rebase onto {label}, merge and remove {path.name} (keep branch)', 'Merge', guard)
        require_unchanged(root, path, fields, removing=not keep_checkout)
        require_unchanged(root, base, base_fields, removing=False)
        current, view = frontend.view(path)
        if current != identity:
            raise ValueError('View changed. No merge performed.')
        frontend.require_idle(identity, view, path)
        if keep_checkout:
            git(base, 'merge', '--ff', '--no-edit', '--no-autostash', '--no-overwrite-ignore', fields['HEAD'])
        else:
            git(path, 'rebase', '--no-update-refs', '--no-autostash', base_fields['HEAD'])
            require_unchanged(root, base, base_fields, removing=False)
            topic = worktrees(root)[path]
            if topic.get('branch') != fields['branch']:
                raise ValueError('Topic branch changed. No merge or cleanup performed.')
            git(base, 'merge', '--ff-only', '--no-overwrite-ignore', topic['HEAD'])
            fields = topic
        git(base, 'merge-base', '--is-ancestor', fields['HEAD'], 'HEAD')
        if frontend.desktop:
            try:
                frontend.focus_merge_destination(root, base)
            except (ValueError, OSError, subprocess.CalledProcessError) as error:
                raise ValueError(f'Merged into {label}, but could not open its space. Source kept: {error}') from error
        if keep_checkout:
            message = f'Merged into {label}. Ignored files and checkout kept.'
            if identity:
                try:
                    current, view = frontend.view(path)
                    if current != identity or (frontend.desktop and view_guard(view) != guard):
                        raise ValueError('View changed.')
                    frontend.require_idle(identity, view, path)
                    frontend.close(path, identity)
                except (ValueError, OSError, subprocess.CalledProcessError) as error:
                    raise ValueError(f'{message} Could not close the view: {error}') from error
                message += ' View closed.'
            return {'message': message}
    elif not approved:
        ui.confirm(f'Remove checkout {path.name} and close its view (keep branch)', 'Remove', guard)
    require_unchanged(root, path, fields)
    current, view = frontend.view(path)
    if current != identity:
        raise ValueError('View changed. No checkout removed.')
    frontend.require_idle(identity, view, path)
    git(root, 'worktree', 'remove', '--', path)
    frontend.close(path, identity)


def main(frontend, ui, action=None):
    cwd = Path(os.fsdecode(git(Path.cwd(), 'rev-parse', '--show-toplevel', capture=True)).rstrip('\n')).resolve()
    rows = worktrees(cwd)
    if frontend.desktop:
        ui.snapshot.append(list(rows.values()))
    root = next(iter(rows))
    if 'bare' in rows[root] or not root.is_dir():
        raise ValueError('This menu needs a primary Git checkout.')
    os.chdir(root)
    topics = {path: fields for path, fields in rows.items()
              if path != root and 'branch' in fields and 'locked' not in fields and 'prunable' not in fields}
    actions = ('add', 'add w/branch', 'add w/prompt', 'open', 'create pull request', 'merge',
               'resolve merge', 'remove', 'close', 'dashboard', 'quit')
    if action is None:
        action = ui.choose('worktree', dict(zip(actions, actions)))
    elif action not in actions:
        raise ValueError(f'Unknown worktree action: {action}')
    if action in ('add', 'add w/branch', 'add w/prompt'):
        ref = None
        if action == 'add w/branch':
            refs = run('git', 'for-each-ref', '--format=%(refname)', '--exclude=refs/remotes/*/HEAD',
                       'refs/heads', 'refs/remotes', capture=True)
            choices = {ref.removeprefix('refs/heads/') if ref.startswith('refs/heads/')
                       else f"{ref.removeprefix('refs/remotes/')} (remote)": ref
                       for ref in os.fsdecode(refs).splitlines()}
            ref = ui.choose('Branch', choices)
        branch = ref.split('/', 2)[2] if ref else ui.query('New branch')
        if ref and ref.startswith('refs/remotes/'):
            branch = branch.split('/', 1)[1]
        git(root, 'check-ref-format', f'refs/heads/{branch}')
        if branch.startswith('-'):
            raise ValueError('A branch name cannot start with a dash.')
        prompt = None
        if action == 'add w/prompt':
            prompt = ui.query('Pi prompt', multiline=True) if frontend.desktop else ui.query('Prompt')
        existing = next((path for path, fields in rows.items() if fields.get('branch') == f'refs/heads/{branch}'), None)
        if existing:
            if ref != f'refs/heads/{branch}':
                raise ValueError(f'That branch already has a checkout: {existing}. Use Open.')
            frontend.open(root, existing)
            return
        path = root.parent / f'{root.name}__worktrees' / quote(branch, safe='')
        if ref == f'refs/heads/{branch}':
            git(root, 'worktree', 'add', '--', path, branch)
        elif ref:
            git(root, 'worktree', 'add', '--track', '-b', branch, '--', path, ref)
        else:
            git(root, 'worktree', 'add', '-b', branch, '--', path, rows[cwd]['HEAD'])
        frontend.open(root, path, prompt)
    elif action == 'open':
        frontend.open(root, pick_checkout(ui, 'Open worktree', rows))
    elif action == 'dashboard':
        if frontend.desktop and len(rows) == 1:
            return {'message': 'No linked worktrees.'}
        open_paths = {path for path, _, _ in frontend.views()}
        entries = {f"{'open' if path in open_paths else 'closed'}  ·  "
                   f"{fields.get('branch', '(detached)').removeprefix('refs/heads/')}  ·  {path}": path
                   for path, fields in rows.items() if not frontend.desktop or path != root}
        frontend.open(root, ui.choose('Worktree dashboard', entries))
    elif action == 'create pull request':
        if frontend.desktop:
            branch = rows[cwd].get('branch', '').removeprefix('refs/heads/')
            if not branch:
                raise ValueError('Check out a branch before creating a pull request.')
            head = ui.query('Published head branch (or owner:branch)', value=branch)
            title = ui.query('Pull request title')
            body = ui.query('Pull request description', optional=True, multiline=True)
            cleanup = False
            if cwd in topics:
                identity, view = frontend.view(cwd)
                cleanup = ui.choose('After GitHub creates the pull request', {
                    'Keep checkout': False, 'Remove checkout and close its view (keep branch)': True,
                }, guard=view_guard(view))
                if cleanup:
                    require_unchanged(root, cwd, topics[cwd])
                    frontend.require_idle(identity, view, cwd)
            ui.confirm(f'Create pull request from {head}?', 'Create pull request')
            url = os.fsdecode(git_pr(cwd, f'--head={head}', f'--title={title}', f'--body={body}', capture=True)).strip()
            if cleanup:
                try:
                    if view_guard(frontend.view(cwd)[1]) != view_guard(view):
                        raise ValueError('View changed. No checkout removed.')
                    retire(frontend, ui, root, cwd, topics[cwd], approved=True)
                except (ValueError, OSError, subprocess.CalledProcessError) as error:
                    raise ValueError(f'Pull request created: {url}. Cleanup stopped: {error}') from error
            return {'message': f'Pull request created: {url}'}
        git_pr(cwd)
        if cwd in topics and ui.choose('Pull request created', {'Keep checkout': False, 'Remove checkout': True}):
            retire(frontend, ui, root, cwd, topics[cwd])
    elif action in ('merge', 'remove'):
        path = pick_checkout(ui, f'{action.title()} worktree', topics)
        destination = None
        if action == 'merge':
            base = pick_checkout(ui, 'Destination branch', {item: rows[item] for item in (root, *topics)
                                                        if item != path and 'branch' in rows[item]})
            destination = (base, rows[base])
        return retire(frontend, ui, root, path, topics[path], destination)
    elif action == 'resolve merge':
        path = pick_checkout(ui, 'Resolve in LazyGit', rows)
        if frontend.desktop:
            terminal = inventory('hc', 'run', '--bg', '--json', '--no-parent', '--cwd', path, '--', 'lazygit', 'status')
            return {'terminal': terminal['address']}
        run('lazygit', '-p', path, 'status')
    elif action == 'close':
        path = pick_checkout(ui, 'Close worktree view', topics)
        identity, view = frontend.view(path)
        if not identity:
            raise ValueError('No open view for this checkout.')
        ui.confirm(f'Close view for {path.name} and end its terminals (keep checkout)', 'Close',
                   view_guard(view) if frontend.desktop else None)
        frontend.close(path, identity)


def git_pr(cwd, *args, capture=False):
    return subprocess.run(['gh', 'pr', 'create', *args], cwd=cwd, check=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def popup(action, answers):
    os.environ.update(GIT_TERMINAL_PROMPT='0', GH_PROMPT_DISABLED='1')
    with os.fdopen(os.dup(sys.stdout.fileno()), 'w', encoding='utf-8') as output:
        os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
        try:
            result = main(Frontend('desktop'), PopupPrompts(json.loads(answers)), action) or {}
        except NeedAnswer as pending:
            result = {'question': pending.args[0]}
        except Cancelled:
            result = {'cancelled': True}
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            result = {'error': str(error)}
        json.dump(result, output)


def launch():
    try:
        result = main(Frontend('cli'), Prompts())
        if result and result.get('message'):
            input(f"{result['message']}\nPress Enter to close. ")
    except (Cancelled, KeyboardInterrupt):
        pass
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f'Worktree menu: {error}', file=sys.stderr)
        input('Press Enter to close. ')
        return 1
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['cli']:
        sys.exit(launch())
    if len(sys.argv) == 4 and sys.argv[1] == 'popup':
        popup(*sys.argv[2:])
    else:
        sys.exit('Usage: worktree-menu.py cli | popup ACTION ANSWERS')
