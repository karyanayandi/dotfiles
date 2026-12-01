import { View, div } from "gpui-kit";
import { h_flex, ScrollHandle, v_flex } from "gpui-base";
import { closeOverlay, props, run, spaces, theme } from "herdr";

export default class SpacePicker extends View {
  init(_props, cx) {
    this.index = 0;
    this.scroll = ScrollHandle.new();
    this.handle = cx.focus_handle();
    this.handle.focus();
  }

  choose(space) {
    if (!space) return;
    closeOverlay(props().overlay);
    run("space.select", { id: space.id });
  }

  render() {
    const list = spaces();
    const t = theme();
    const index = Math.min(this.index, Math.max(0, list.length - 1));
    return v_flex()
      .id("space-picker")
      .track_focus(this.handle)
      .on_key_down((e, cx) => {
        const { key, modifiers } = e;
        const plain =
          !modifiers.control && !modifiers.alt && !modifiers.platform && !modifiers.shift;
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
          .child(div().font_semibold().child("Spaces"))
          .child(div().text_color(t.dim).child("↑/k ↓/j Move   Enter/l Open   Esc/h Close")),
      )
      .child(
        v_flex()
          .id("space-picker-list")
          .h(Math.min(320, Math.max(1, list.length) * 32))
          .min_h(0)
          .overflow_y_scrollbar()
          .track_scroll(this.scroll)
          .when(!list.length, (el) => el.child(div().text_color(t.dim).child("No spaces")))
          .children(
            list.map((space, i) =>
              h_flex()
                .id(space.id)
                .h(32)
                .flex_none()
                .items_center()
                .px(8)
                .rounded(5)
                .cursor_pointer()
                .hover((el) => el.bg(t.hover))
                .when(i === index, (el) => el.bg(t.selected))
                .on_click(() => this.choose(space))
                .child(div().min_w(0).flex_1().truncate().child(space.name)),
            ),
          ),
      );
  }
}
