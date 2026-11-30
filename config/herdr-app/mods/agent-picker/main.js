import { View, div } from "gpui-kit";
import { h_flex, ScrollHandle, v_flex } from "gpui-base";
import { agents, closeOverlay, props, run, theme } from "herdr";

export default class AgentPicker extends View {
  init(_props, cx) {
    this.index = 0;
    this.scroll = ScrollHandle.new();
    this.handle = cx.focus_handle();
    this.handle.focus();
  }

  choose(agent) {
    if (!agent) return;
    closeOverlay(props().overlay);
    run("agent.focus", { terminal: agent.address });
  }

  render() {
    const list = agents();
    const t = theme();
    const index = Math.min(this.index, Math.max(0, list.length - 1));
    return v_flex()
      .id("agent-picker")
      .track_focus(this.handle)
      .on_key_down((e, cx) => {
        const { key, modifiers } = e;
        const plain = !modifiers.control && !modifiers.alt && !modifiers.platform && !modifiers.shift;
        if (key === "escape" || (plain && key === "h")) closeOverlay(props().overlay);
        else if (key === "enter" || (plain && key === "l")) this.choose(list[index]);
        else if (key === "up" || key === "down" || (plain && (key === "j" || key === "k"))) {
          if (list.length) {
            const step = key === "up" || key === "k" ? -1 : 1;
            this.index = (index + step + list.length) % list.length;
            this.scroll.scroll_to_item(this.index);
            cx.notify();
          }
        } else return;
        cx.stop_propagation();
      })
      .size_full().min_h(0).p(14).gap(8).rounded(8).bg(t.popover)
      .text_size(13).text_color(t.foreground)
      .child(h_flex().justify_between()
        .child(div().font_semibold().child("Agents"))
        .child(div().text_color(t.dim).child("↑/k ↓/j Select   Enter/l Open   Esc/h Close")))
      .child(v_flex().id("agent-picker-list").h(Math.min(320, Math.max(1, list.length) * 32))
        .min_h(0).overflow_y_scrollbar().track_scroll(this.scroll)
        .when(!list.length, (el) => el.child(div().text_color(t.dim).child("No running agents")))
        .children(list.map((agent, i) =>
          h_flex().id(agent.address).h(32).flex_none().items_center().gap(8).px(8).rounded(5)
            .cursor_pointer().hover((el) => el.bg(t.hover)).when(i === index, (el) => el.bg(t.selected))
            .on_click(() => this.choose(agent))
            .child(div().min_w(0).flex_1().truncate().child(`${agent.space_name} · ${agent.tab_name}`))
            .child(div().text_color(t[agent.status] ?? t.dim).child(`${agent.program?.name ?? "Agent"} · ${agent.status}`)),
        )));
  }
}
