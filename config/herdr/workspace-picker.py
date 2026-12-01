import json
import os
import subprocess


def main():
    result = subprocess.check_output(["herdr", "workspace", "list"])
    workspaces = json.loads(result)["result"]["workspaces"]
    if not workspaces:
        return

    rows = []
    for workspace in workspaces:
        identity = workspace["workspace_id"]
        label = "".join(
            char if char.isprintable() else " "
            for char in (workspace["label"] or identity)
        )
        rows.append(f"{identity}\t{label}\0")

    env = dict(os.environ, FZF_DEFAULT_OPTS="", FZF_DEFAULT_OPTS_FILE="")
    choice = subprocess.run(
        [
            "fzf",
            "--no-input",
            "--layout=reverse",
            "--cycle",
            "--read0",
            "--print0",
            "--delimiter=\t",
            "--with-nth=2..",
            "--header=Spaces  j/k · l/Enter · h/Esc",
            "--bind=j:down,k:up,l:accept,h:abort",
        ],
        input="".join(rows),
        stdout=subprocess.PIPE,
        text=True,
        env=env,
        check=False,
    )
    if choice.returncode == 130:
        return
    choice.check_returncode()
    identity = choice.stdout.split("\t", 1)[0]
    subprocess.run(
        ["herdr", "workspace", "focus", identity], stdout=subprocess.DEVNULL, check=True
    )


if __name__ == "__main__":
    main()
