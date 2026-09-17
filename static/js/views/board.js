import * as api from "../api.js";
import { categoryName, formatWhen, loadAll, state, visualState } from "../state.js";
import { el, guard, openTaskModal } from "../ui.js";

const COLUMNS = [
  { status: "todo", label: "Запланировано" },
  { status: "in_progress", label: "В работе" },
  { status: "done", label: "Выполнено" },
];

function card(task) {
  const visual = visualState(task);
  const name = categoryName(task.category_id);

  const meta = [];
  if (name) meta.push(el("span", { class: "tag", text: name }));
  if (task.due_at) {
    meta.push(
      el("span", {
        class: `when${visual === "overdue" ? " late" : ""}`,
        text: `до ${formatWhen(task.due_at)}`,
      })
    );
  } else if (task.start_at) {
    meta.push(el("span", { class: "when", text: `с ${formatWhen(task.start_at)}` }));
  }
  if (task.recurring_rule_id) meta.push(el("span", { class: "when", text: "↻" }));

  const node = el("article", {
    class: "card",
    draggable: "true",
    dataset: { state: visual, id: task.id },
    onclick: () => openTaskModal(task),
    ondragstart: (event) => {
      event.dataTransfer.setData("text/plain", String(task.id));
      event.dataTransfer.effectAllowed = "move";
      node.classList.add("dragging");
    },
    ondragend: () => node.classList.remove("dragging"),
  }, [
    el("div", { class: "card-title", text: task.title }),
    meta.length ? el("div", { class: "card-meta" }, meta) : null,
  ]);

  return node;
}

function column({ status, label }) {
  const tasks = state.tasks.filter((task) => task.status === status);

  const body = el("div", { class: "column-body" },
    tasks.length
      ? tasks.map(card)
      : [el("div", { class: "column-empty", text: "Перетащите задачу сюда" })]
  );

  const node = el("section", {
    class: "column",
    ondragover: (event) => {
      event.preventDefault();
      event.dataTransfer.dropEffect = "move";
      node.classList.add("drop-target");
    },
    ondragleave: (event) => {
      // покидание дочернего элемента не считается выходом из колонки
      if (!node.contains(event.relatedTarget)) node.classList.remove("drop-target");
    },
    ondrop: (event) => {
      event.preventDefault();
      node.classList.remove("drop-target");

      const id = Number(event.dataTransfer.getData("text/plain"));
      const task = state.tasks.find((item) => item.id === id);
      if (!task || task.status === status) return;

      guard(async () => {
        await api.updateTask(id, { status });
        await loadAll();
      });
    },
  }, [
    el("div", { class: "column-head" }, [
      el("span", { class: `dot ${status}` }),
      label,
      el("b", { text: String(tasks.length) }),
    ]),
    body,
  ]);

  return node;
}

export function renderBoard() {
  return el("div", {}, [
    el("div", { class: "composer-row", style: { marginBottom: "14px", marginTop: 0 } }, [
      el("button", {
        class: "btn btn-primary",
        text: "Новая задача",
        onclick: () =>
          openTaskModal(null, {
            category_id: state.categoryFilter ? Number(state.categoryFilter) : null,
          }),
      }),
      el("span", { text: "Карточки перетаскиваются между колонками" }),
    ]),
    el("div", { class: "board" }, COLUMNS.map(column)),
  ]);
}
