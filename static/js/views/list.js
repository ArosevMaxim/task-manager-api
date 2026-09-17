import * as api from "../api.js";
import {
  STATUS_ORDER,
  VISUAL_LABEL,
  categoryName,
  formatWhen,
  loadAll,
  state,
  visualState,
} from "../state.js";
import { el, guard, openTaskModal } from "../ui.js";

const FILTERS = [
  { value: "", label: "Все" },
  { value: "todo", label: "Запланировано" },
  { value: "in_progress", label: "В работе" },
  { value: "done", label: "Выполнено" },
];

function composer() {
  const input = el("input", {
    class: "composer-main",
    type: "text",
    placeholder: "Например: подготовить отчёт за сентябрь",
  });

  const due = el("input", { class: "field", type: "date", style: { width: "auto" } });

  const submit = () =>
    guard(async () => {
      const title = input.value.trim();
      if (!title) {
        input.focus();
        return;
      }

      const payload = { title };
      if (state.categoryFilter) payload.category_id = Number(state.categoryFilter);
      if (due.value) payload.due_at = new Date(`${due.value}T23:59`).toISOString();

      await api.createTask(payload);
      input.value = "";
      due.value = "";
      input.focus();
      await loadAll();
    });

  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") submit();
  });

  const current = state.categories.find(
    (category) => String(category.id) === String(state.categoryFilter)
  );

  return el("div", { class: "composer" }, [
    input,
    el("div", { class: "composer-row" }, [
      el("span", { text: current ? `Категория: ${current.name}` : "Без категории" }),
      el("label", { class: "row", style: { gap: "6px" } }, [
        "Срок",
        due,
      ]),
      el("button", {
        class: "btn btn-primary",
        text: "Добавить",
        style: { marginLeft: "auto" },
        onclick: submit,
      }),
      el("button", {
        class: "btn",
        text: "Подробно…",
        onclick: () => openTaskModal(null, { title: input.value.trim() || undefined }),
      }),
    ]),
  ]);
}

function statusFilter() {
  return el(
    "div",
    { class: "status-filter" },
    FILTERS.map((filter) =>
      el("button", {
        class: state.statusFilter === filter.value ? "active" : "",
        text: filter.label,
        onclick: () =>
          guard(async () => {
            state.statusFilter = filter.value;
            await loadAll();
          }),
      })
    )
  );
}

function taskRow(task) {
  const visual = visualState(task);

  const chip = el("button", {
    class: "chip",
    dataset: { state: visual },
    title: "Сменить состояние",
    onclick: () =>
      guard(async () => {
        const next = STATUS_ORDER[(STATUS_ORDER.indexOf(task.status) + 1) % 3];
        await api.updateTask(task.id, { status: next });
        await loadAll();
      }),
  }, [el("span", { class: `dot ${visual}` }), VISUAL_LABEL[visual]]);

  const parts = [
    chip,
    el("span", {
      class: "title",
      text: task.title,
      title: task.description || "Открыть задачу",
      onclick: () => openTaskModal(task),
    }),
  ];

  const name = categoryName(task.category_id);
  if (name) parts.push(el("span", { class: "tag", text: name }));

  if (task.due_at) {
    parts.push(
      el("span", {
        class: `when${visual === "overdue" ? " late" : ""}`,
        text: `до ${formatWhen(task.due_at)}`,
      })
    );
  } else if (task.start_at) {
    parts.push(el("span", { class: "when", text: `с ${formatWhen(task.start_at)}` }));
  }

  parts.push(
    el("button", {
      class: "icon-btn",
      text: "×",
      title: "Удалить задачу",
      onclick: () =>
        guard(async () => {
          await api.deleteTask(task.id);
          await loadAll();
        }),
    })
  );

  return el("div", {
    class: `task-row${task.status === "done" ? " is-done" : ""}`,
  }, parts);
}

export function renderList() {
  const rows = state.tasks.length
    ? state.tasks.map(taskRow)
    : [
        el("p", {
          class: "empty",
          text:
            state.statusFilter || state.categoryFilter
              ? "Здесь пусто. Снимите фильтр или добавьте задачу."
              : "Первая задача начинается со строки выше.",
        }),
      ];

  return el("div", {}, [composer(), statusFilter(), el("div", {}, rows)]);
}
