import * as api from "./api.js";
import {
  VISUAL_LABEL,
  WEEKDAYS,
  fromLocalInput,
  loadAll,
  pad2,
  ruleScheduleToUtc,
  state,
  toLocalInput,
  visualState,
} from "./state.js";

export function el(tag, props = {}, children = []) {
  const node = document.createElement(tag);

  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key === "style") Object.assign(node.style, value);
    else if (value !== null && value !== undefined && value !== false) {
      node.setAttribute(key, value === true ? "" : value);
    }
  }

  for (const child of [].concat(children)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(typeof child === "string" ? document.createTextNode(child) : child);
  }

  return node;
}

let toastTimer = null;

export function toast(message) {
  const node = document.getElementById("toast");
  node.textContent = message;
  node.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => node.classList.remove("show"), 3400);
}

export async function guard(fn) {
  try {
    await fn();
  } catch (error) {
    toast(error.message);
  }
}

const modalRoot = () => document.getElementById("modal-root");

export function closeModal() {
  modalRoot().textContent = "";
  document.removeEventListener("keydown", escHandler);
}

function escHandler(event) {
  if (event.key === "Escape") closeModal();
}

export function openModal(title, body, actions) {
  const modal = el("div", { class: "modal", role: "dialog", "aria-modal": "true" }, [
    el("h2", { text: title }),
    body,
    el("div", { class: "modal-actions" }, actions),
  ]);

  const overlay = el("div", {
    class: "overlay",
    onclick: (event) => {
      if (event.target === overlay) closeModal();
    },
  }, [modal]);

  modalRoot().textContent = "";
  modalRoot().append(overlay);
  document.addEventListener("keydown", escHandler);

  const firstField = modal.querySelector("input, textarea, select");
  if (firstField) firstField.focus();
  return modal;
}

function categorySelect(selectedId) {
  const select = el("select", { class: "field" }, [
    el("option", { value: "", text: "Без категории" }),
    ...state.categories.map((category) =>
      el("option", { value: category.id, text: category.name })
    ),
  ]);
  select.value = selectedId ?? "";
  return select;
}

export function openTaskModal(task = null, preset = {}) {
  const isNew = task === null;
  const data = task ?? preset;

  const selectedStart = data.start_at ? new Date(data.start_at) : null;
  const selectedEnd = data.due_at ? new Date(data.due_at) : null;
  const selectedMinutes =
    selectedStart && selectedEnd ? Math.round((selectedEnd - selectedStart) / 60000) : null;

  const title = el("input", {
    class: "field",
    type: "text",
    maxlength: 200,
    placeholder: "Что нужно сделать",
    value: data.title ?? "",
  });

  const description = el("textarea", {
    class: "field",
    placeholder: "Описание, детали, ссылки",
    text: data.description ?? "",
  });

  const category = categorySelect(data.category_id);

  const startAt = el("input", {
    class: "field",
    type: "datetime-local",
    value: toLocalInput(data.start_at),
  });

  const dueAt = el("input", {
    class: "field",
    type: "datetime-local",
    value: toLocalInput(data.due_at),
  });

  const status = el("select", { class: "field" }, [
    el("option", { value: "todo", text: "Запланировано" }),
    el("option", { value: "in_progress", text: "В работе" }),
    el("option", { value: "done", text: "Выполнено" }),
  ]);
  status.value = data.status ?? "todo";

  const repeat = el("input", { type: "checkbox" });

  const frequency = el("select", { class: "field" }, [
    el("option", { value: "daily", text: "Каждый день" }),
    el("option", { value: "weekly", text: "Каждую неделю" }),
    el("option", { value: "monthly", text: "Каждый месяц" }),
  ]);

  const weekday = el("select", { class: "field" },
    WEEKDAYS.map((name, index) => el("option", { value: index, text: name }))
  );

  const dayOfMonth = el("input", {
    class: "field",
    type: "number",
    min: 1,
    max: 28,
    value: selectedStart ? Math.min(28, selectedStart.getDate()) : 1,
  });

  const time = el("input", {
    class: "field",
    type: "time",
    value: selectedStart
      ? `${pad2(selectedStart.getHours())}:${pad2(selectedStart.getMinutes())}`
      : "09:00",
  });

  const duration = el("input", {
    class: "field",
    type: "number",
    min: 1,
    placeholder: "не ограничено",
    value: selectedMinutes ?? data.duration_minutes ?? "",
  });

  if (selectedStart) {
    weekday.value = String((selectedStart.getDay() + 6) % 7);
  }

  const onceBox = el("div", {}, [
    el("div", { class: "split" }, [
      el("label", { class: "stack" }, [el("span", { text: "Начало" }), startAt]),
      el("label", { class: "stack" }, [el("span", { text: "Окончание" }), dueAt]),
    ]),
    el("label", { class: "stack" }, [el("span", { text: "Состояние" }), status]),
  ]);

  const weekdayBox = el("label", { class: "stack" }, [
    el("span", { text: "День недели" }),
    weekday,
  ]);

  const monthBox = el("label", { class: "stack" }, [
    el("span", { text: "Число месяца (1–28)" }),
    dayOfMonth,
  ]);

  const repeatBox = el("div", { class: "hidden" }, [
    el("div", { class: "split" }, [
      el("label", { class: "stack" }, [el("span", { text: "Как часто" }), frequency]),
      el("label", { class: "stack" }, [el("span", { text: "Во сколько" }), time]),
    ]),
    weekdayBox,
    monthBox,
    el("label", { class: "stack" }, [
      el("span", { text: "Длительность, мин" }),
      duration,
    ]),
    el("p", {
      class: "hint-text",
      text: "Если длительность пуста, у созданных задач не будет крайнего срока.",
    }),
  ]);

  const syncFrequency = () => {
    weekdayBox.classList.toggle("hidden", frequency.value !== "weekly");
    monthBox.classList.toggle("hidden", frequency.value !== "monthly");
  };
  frequency.addEventListener("change", syncFrequency);
  syncFrequency();

  const syncMode = () => {
    onceBox.classList.toggle("hidden", repeat.checked);
    repeatBox.classList.toggle("hidden", !repeat.checked);
  };
  repeat.addEventListener("change", syncMode);

  const repeatToggle = el("label", { class: "check" }, [
    repeat,
    el("span", {}, [
      "Повторять задачу",
      el("small", { text: "Будет создаваться автоматически по расписанию" }),
    ]),
  ]);

  const parts = [];

  if (!isNew) {
    const visual = visualState(task);
    if (task.status !== "done") {
      parts.push(
        el("button", {
          class: "btn btn-done",
          text: "Задача выполнена",
          onclick: () =>
            guard(async () => {
              await api.updateTask(task.id, { status: "done" });
              closeModal();
              await loadAll();
            }),
        })
      );
    } else {
      parts.push(
        el("div", { class: "state-banner" }, [
          el("span", { class: "dot done" }),
          "Задача выполнена",
        ])
      );
    }

    if (visual === "overdue") {
      parts.push(
        el("div", { class: "state-banner" }, [
          el("span", { class: "dot overdue" }),
          `Состояние: ${VISUAL_LABEL.overdue}`,
        ])
      );
    }
  }

  parts.push(
    el("label", { class: "stack" }, [el("span", { text: "Название" }), title]),
    el("label", { class: "stack" }, [el("span", { text: "Описание" }), description]),
    el("label", { class: "stack" }, [el("span", { text: "Категория" }), category]),
    isNew ? repeatToggle : null,
    onceBox,
    repeatBox
  );

  syncMode();

  const save = el("button", {
    class: "btn btn-primary",
    text: isNew ? "Создать" : "Сохранить",
    onclick: () =>
      guard(async () => {
        const value = title.value.trim();
        if (!value) {
          title.focus();
          return;
        }

        const categoryId = category.value ? Number(category.value) : null;
        const minutes = duration.value ? Number(duration.value) : null;

        if (isNew && repeat.checked) {
          const [hour, minute] = time.value.split(":").map(Number);
          const schedule = ruleScheduleToUtc({
            frequency: frequency.value,
            weekday: Number(weekday.value),
            dayOfMonth: Number(dayOfMonth.value),
            hour,
            minute,
          });

          await api.createRule({
            title: value,
            description: description.value.trim() || null,
            duration_minutes: minutes,
            frequency: frequency.value,
            category_id: categoryId,
            ...schedule,
          });

          closeModal();
          await loadAll();
          toast("Правило создано. Задачи появятся по расписанию.");
          return;
        }

        const payload = {
          title: value,
          description: description.value.trim() || null,
          category_id: categoryId,
          start_at: fromLocalInput(startAt.value),
          due_at: fromLocalInput(dueAt.value),
          duration_minutes: null,
          status: status.value,
        };

        if (isNew) await api.createTask(payload);
        else await api.updateTask(task.id, payload);

        closeModal();
        await loadAll();
      }),
  });

  const actions = [save, el("button", { class: "btn", text: "Отмена", onclick: closeModal })];

  if (!isNew) {
    actions.push(
      el("span", { class: "spacer" }),
      el("button", {
        class: "btn btn-danger",
        text: "Удалить",
        onclick: () =>
          guard(async () => {
            await api.deleteTask(task.id);
            closeModal();
            await loadAll();
          }),
      })
    );
  }

  openModal(isNew ? "Новая задача" : "Задача", el("div", {}, parts), actions);
}

export function openRuleModal(rule) {
  const body = el("div", {}, [
    el("div", { class: "state-banner" }, [
      el("span", { class: "dot todo" }),
      "Повторяющаяся задача. Здесь показано будущее появление.",
    ]),
    el("label", { class: "stack" }, [
      el("span", { text: "Название" }),
      el("input", { class: "field", type: "text", value: rule.title, readonly: true }),
    ]),
    rule.description
      ? el("label", { class: "stack" }, [
          el("span", { text: "Описание" }),
          el("textarea", { class: "field", readonly: true, text: rule.description }),
        ])
      : null,
  ]);

  openModal("Правило повторения", body, [
    el("button", { class: "btn", text: "Закрыть", onclick: closeModal }),
    el("span", { class: "spacer" }),
    el("button", {
      class: "btn btn-danger",
      text: "Удалить правило",
      onclick: () =>
        guard(async () => {
          await api.deleteRule(rule.id);
          closeModal();
          await loadAll();
          toast("Правило удалено. Созданные задачи остались.");
        }),
    }),
  ]);
}
