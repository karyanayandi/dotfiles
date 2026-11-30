import { View, div } from "gpui-kit";
import {
  h_flex,
  Input,
  InputState,
  ScrollHandle,
  Textarea,
  TextareaState,
  v_flex,
} from "gpui-base";
import { closeOverlay, exec, focused, hc, props, run, spaces, terminals, theme } from "herdr";

const actions = [
  ["add", "New branch"],
  ["add w/branch", "Existing branch"],
  ["add w/prompt", "New branch with Pi prompt"],
  ["open", "Open worktree"],
  ["create pull request", "Create pull request"],
  ["merge", "Merge worktree"],
  ["resolve merge", "Resolve merge in LazyGit"],
  ["remove", "Remove worktree"],
  ["close", "Close worktree view"],
  ["dashboard", "Worktree dashboard"],
];

export default class WorktreeMenu extends View {
  init(_props, cx) {
    const source = focused();
    const space = spaces().find((item) => item.id === source?.space);
    this.folder = space?.machine === null ? (source?.cwd ?? space.folder) : null;
    this.overlay = props().overlay;
    this.index = 0;
    this.scroll = ScrollHandle.new();
    this.handle = cx.focus_handle();
    this.handle.focus();
  }

  back(cx) {
    if (this.busy) return;
    if (!this.action) {
      closeOverlay(this.overlay);
      return;
    }
    this.action = null;
    this.question = null;
    this.input = null;
    this.message = null;
    this.index = 0;
    this.scroll.scroll_to_item(0);
    this.handle.focus();
    cx.notify();
  }

  select(value, cx) {
    if (this.busy || value == null || this.message) return;
    if (!this.action) {
      this.action = value;
      this.answers = [];
    } else {
      this.answers.push({ token: this.question.token, value });
    }
    this.busy = true;
    cx.notify();
    cx.spawn(async (cx) => {
      try {
        const result = await exec(
          "sh",
          [
            "-c",
            'exec python3 "${XDG_CONFIG_HOME:-$HOME/.config}/herdr/worktree-menu.py" popup "$1" "$2" </dev/null',
            "worktree-menu",
            this.action,
            JSON.stringify(this.answers),
          ],
          { cwd: this.folder, timeout: 120000 },
        );
        if (result.code !== 0)
          throw new Error(result.stderr.trim() || "Cannot run worktree action.");
        const reply = JSON.parse(result.stdout);
        this.question = reply.question;
        this.input = null;
        this.index = 0;
        this.scroll.scroll_to_item(0);
        if (reply.question?.input) {
          const { value, multiline } = reply.question;
          const state = multiline
            ? TextareaState.new({ value, rows: 4 })
            : InputState.new({ value });
          this.input = state;
          state.on("submit", (event, cx) => {
            if (!multiline || event.secondary) this.submit(cx);
          });
          state.focus();
        } else {
          this.handle.focus();
        }
        if (reply.error) {
          this.message = [reply.error, result.stderr.trim()].filter(Boolean).join("\n");
        } else if (reply.message) {
          this.message = reply.message;
        } else if (reply.cancelled) {
          this.busy = false;
          this.back(cx);
        } else if (!reply.question) {
          if (reply.terminal) {
            // Wait for Herdr App to see the terminal started by hc.
            for (let attempt = 0; attempt < 30; attempt++) {
              if (
                terminals().some((item) => item.address === reply.terminal && item.state === "live")
              ) {
                closeOverlay(this.overlay);
                run("terminal.peek", { terminal: reply.terminal });
                return;
              }
              await cx.sleep(100);
            }
            await hc(["kill", reply.terminal]);
            throw new Error("Herdr App could not open the LazyGit preview.");
          }
          closeOverlay(this.overlay);
          return;
        }
      } catch (error) {
        this.message = String(error);
        this.handle.focus();
      }
      this.busy = false;
      cx.notify();
    });
  }

  submit(cx) {
    const value = this.input?.value();
    if (value != null && (this.question.optional || value.trim())) this.select(value, cx);
  }

  render() {
    const t = theme();
    const question = this.question;
    const input = this.input;
    const list =
      !this.folder || this.busy || this.message || input
        ? []
        : (question?.choices.map((choice) => [choice, choice]) ?? actions);
    const hint = input ? "Esc Close" : "↑/k ↓/j Select   Enter/l Open   Esc Close";
    return v_flex()
      .id("worktree-menu")
      .track_focus(this.handle)
      .on_key_down((e, cx) => {
        const { key, modifiers } = e;
        const plain =
          !modifiers.control && !modifiers.alt && !modifiers.platform && !modifiers.shift;
        if (key === "escape") closeOverlay(this.overlay);
        else if (!input && plain && key === "h") this.back(cx);
        else if (input || this.busy) return;
        else if (key === "enter" || (plain && key === "l")) {
          if (this.message) this.back(cx);
          else this.select(list[this.index]?.[0], cx);
        } else if (key === "up" || key === "down" || (plain && (key === "j" || key === "k"))) {
          if (list.length) {
            const step = key === "up" || key === "k" ? -1 : 1;
            this.index = (this.index + step + list.length) % list.length;
            this.scroll.scroll_to_item(this.index);
            cx.notify();
          }
        } else return;
        cx.stop_propagation();
      })
      .size_full()
      .min_h(0)
      .p(14)
      .gap(8)
      .rounded(8)
      .bg(t.popover)
      .text_size(13)
      .text_color(t.foreground)
      .child(
        h_flex()
          .justify_between()
          .child(div().font_semibold().child("Worktrees"))
          .child(
            h_flex()
              .gap(10)
              .items_center()
              .child(div().text_color(t.dim).child(hint))
              .when(this.action && !this.busy, (el) =>
                el.child(
                  div()
                    .id("worktree-back")
                    .px(6)
                    .rounded(5)
                    .cursor_pointer()
                    .hover((item) => item.bg(t.hover))
                    .on_click((_event, cx) => this.back(cx))
                    .child("Back"),
                ),
              ),
          ),
      )
      .when(!this.folder, (el) => el.child(div().child("Open a local Git terminal first.")))
      .when(this.busy, (el) => el.child(div().child("Working…")))
      .when(!this.busy && this.message, (el) =>
        el.child(
          v_flex()
            .id("worktree-result")
            .h(Math.min(200, 24 * this.message.split("\n").length))
            .min_h(0)
            .overflow_y_scrollbar()
            .child(div().child(this.message)),
        ),
      )
      .when(!this.busy && !this.message && question, (el) =>
        el.child(div().font_semibold().child(question.prompt)),
      )
      .when(!this.busy && !this.message && input, (el) =>
        el
          .child(
            div()
              .p(8)
              .rounded(5)
              .bg(t.selected)
              .child(question.multiline ? Textarea.new(input) : Input.new(input)),
          )
          .child(
            h_flex()
              .justify_end()
              .child(
                div()
                  .id("worktree-submit")
                  .px(10)
                  .py(6)
                  .rounded(5)
                  .bg(t.selected)
                  .cursor_pointer()
                  .on_click((_event, cx) => this.submit(cx))
                  .child("Continue"),
              ),
          ),
      )
      .when(list.length > 0, (el) =>
        el.child(
          v_flex()
            .id("worktree-menu-list")
            .h(Math.min(320, list.length * 32))
            .min_h(0)
            .overflow_y_scrollbar()
            .track_scroll(this.scroll)
            .children(
              list.map(([value, label], i) =>
                h_flex()
                  .id(`worktree-choice-${i}`)
                  .h(32)
                  .flex_none()
                  .items_center()
                  .px(8)
                  .rounded(5)
                  .cursor_pointer()
                  .hover((el) => el.bg(t.hover))
                  .when(i === this.index, (el) => el.bg(t.selected))
                  .on_click((_event, cx) => this.select(value, cx))
                  .child(div().truncate().child(label)),
              ),
            ),
        ),
      );
  }
}
