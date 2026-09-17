import {
  addDays,
  describeRule,
  formatTime,
  sameDay,
  startOfWeek,
  state,
  timedState,
} from "../state.js";
import { el, openRuleModal, openTaskModal } from "../ui.js";

const HOUR_PX = 40;
const MIN_EVENT_PX = 14;
const DAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];

function taskInterval(task) {
  const startSource = task.start_at ?? task.started_at;
  const start = startSource ? new Date(startSource) : null;
  const due = task.due_at ? new Date(task.due_at) : null;

  if (start && due) return { from: start, to: due };
  if (start && task.duration_minutes) {
    return { from: start, to: new Date(start.getTime() + task.duration_minutes * 60000) };
  }
  if (start) return { from: start, to: start };
  if (due) return { from: due, to: due };
  return null;
}

function ruleOccurrences(rule, weekStart, weekEnd) {
  const result = [];
  const cursor = new Date(weekStart.getTime() - 86400000);
  const limit = new Date(weekEnd.getTime() + 86400000);

  while (cursor < limit) {
    const year = cursor.getUTCFullYear();
    const month = cursor.getUTCMonth();
    const day = cursor.getUTCDate();

    let fires = rule.frequency === "daily";
    if (rule.frequency === "weekly") {
      fires = (new Date(Date.UTC(year, month, day)).getUTCDay() + 6) % 7 === rule.weekday;
    }
    if (rule.frequency === "monthly") fires = day === rule.day_of_month;

    if (fires) {
      const at = new Date(Date.UTC(year, month, day, rule.hour, rule.minute));
      if (at >= weekStart && at < weekEnd) result.push(at);
    }

    cursor.setUTCDate(day + 1);
  }

  return result;
}

function layout(items) {
  const sorted = [...items].sort((a, b) => a.from - b.from);
  const placed = [];
  let group = [];
  let groupEnd = null;

  const flush = () => {
    group.forEach((item, index) => {
      item.width = 1 / group.length;
      item.offset = index / group.length;
      placed.push(item);
    });
    group = [];
    groupEnd = null;
  };

  for (const item of sorted) {
    const reach = Math.max(item.to.getTime(), item.from.getTime() + 20 * 60000);
    if (groupEnd !== null && item.from.getTime() >= groupEnd) flush();
    group.push(item);
    groupEnd = groupEnd === null ? reach : Math.max(groupEnd, reach);
  }
  if (group.length) flush();

  return placed;
}

function collectEvents(weekStart, weekEnd) {
  const events = [];

  for (const task of state.tasks) {
    const interval = taskInterval(task);
    if (!interval) continue;
    if (interval.to < weekStart || interval.from >= weekEnd) continue;
    events.push({ kind: "task", task, ...interval });
  }

  const taken = new Set(
    state.tasks
      .filter((task) => task.recurring_rule_id && task.start_at)
      .map((task) => `${task.recurring_rule_id}:${new Date(task.start_at).getTime()}`)
  );

  for (const rule of state.rules) {
    if (!rule.is_active) continue;

    for (const at of ruleOccurrences(rule, weekStart, weekEnd)) {
      if (taken.has(`${rule.id}:${at.getTime()}`)) continue;
      const to = rule.duration_minutes
        ? new Date(at.getTime() + rule.duration_minutes * 60000)
        : at;
      events.push({ kind: "rule", rule, from: at, to });
    }
  }

  return events;
}

export function renderCalendar(rerender) {
  const weekStart = state.weekStart;
  const weekEnd = addDays(weekStart, 7);
  const today = new Date();

  const shiftWeek = (weeks) => {
    state.weekStart = addDays(weekStart, weeks * 7);
    rerender();
  };

  const rangeLabel =
    `${weekStart.toLocaleDateString("ru-RU", { day: "numeric", month: "long" })} — ` +
    `${addDays(weekStart, 6).toLocaleDateString("ru-RU", {
      day: "numeric",
      month: "long",
      year: "numeric",
    })}`;

  const head = el("div", { class: "cal-head" }, [
    el("button", { class: "btn", text: "←", title: "Предыдущая неделя", onclick: () => shiftWeek(-1) }),
    el("button", {
      class: "btn",
      text: "Сегодня",
      onclick: () => {
        state.weekStart = startOfWeek(new Date());
        rerender();
      },
    }),
    el("button", { class: "btn", text: "→", title: "Следующая неделя", onclick: () => shiftWeek(1) }),
    el("span", { class: "range", text: rangeLabel }),
    el("span", { class: "hint", text: "Выделите часы мышью, чтобы создать задачу" }),
  ]);

  const dayHeads = el("div", { class: "cal-days" }, [
    el("div", {}),
    ...Array.from({ length: 7 }, (_, index) => {
      const date = addDays(weekStart, index);
      return el("div", { class: `cal-day-name${sameDay(date, today) ? " today" : ""}` }, [
        DAY_NAMES[index],
        el("b", { text: String(date.getDate()) }),
      ]);
    }),
  ]);

  const gutter = el("div", { class: "cal-gutter" },
    Array.from({ length: 24 }, (_, hour) =>
      el("div", { class: "cal-hour-label", text: hour ? `${String(hour).padStart(2, "0")}:00` : "" })
    )
  );

  const events = collectEvents(weekStart, weekEnd);

  const columns = Array.from({ length: 7 }, (_, index) => {
    const dayStart = addDays(weekStart, index);
    const dayEnd = addDays(dayStart, 1);

    const column = el("div", {
      class: `cal-col${index >= 5 ? " weekend" : ""}`,
      dataset: { day: index },
      style: { height: `${24 * HOUR_PX}px` },
    });

    const dayEvents = events
      .filter((event) => event.from >= dayStart && event.from < dayEnd)
      .map((event) => ({ ...event, to: event.to > dayEnd ? dayEnd : event.to }));

    for (const item of layout(dayEvents)) {
      const topPx = ((item.from - dayStart) / 3600000) * HOUR_PX;
      const rawPx = ((item.to - item.from) / 3600000) * HOUR_PX;
      const heightPx = Math.max(MIN_EVENT_PX, rawPx - 2);
      const isShort = heightPx <= 24;

      const isRule = item.kind === "rule";
      const label = isRule ? item.rule.title : item.task.title;
      const visual = isRule ? "todo" : timedState(item.task, item.from, item.to);

      const hint = isRule
        ? `${label}\n${describeRule(item.rule)}`
        : `${label}\n${formatTime(item.from)} — ${formatTime(item.to)}`;

      column.append(
        el("div", {
          class: `cal-event${isShort ? " short" : ""}${isRule ? " ghost" : ""}`,
          dataset: { state: visual },
          title: hint,
          style: {
            top: `${topPx}px`,
            height: `${heightPx}px`,
            left: `calc(${item.offset * 100}% + 2px)`,
            width: `calc(${item.width * 100}% - 4px)`,
          },
          onclick: (event) => {
            event.stopPropagation();
            if (isRule) openRuleModal(item.rule);
            else openTaskModal(item.task);
          },
        }, [
          el("div", { class: "ev-title", text: isRule ? `↻ ${label}` : label }),
          el("div", { class: "ev-time", text: formatTime(item.from) }),
        ])
      );
    }

    if (sameDay(dayStart, today)) {
      const minutes = today.getHours() * 60 + today.getMinutes();
      column.append(
        el("div", { class: "cal-now", style: { top: `${(minutes / 60) * HOUR_PX}px` } })
      );
    }

    return column;
  });

  const grid = el("div", { class: "cal-grid" }, [gutter, ...columns]);
  attachSelection(grid, columns, weekStart);

  const scroll = el("div", { class: "cal-scroll" }, [grid]);
  requestAnimationFrame(() => {
    scroll.scrollTop = 7 * HOUR_PX;
  });

  const legend = el("div", { class: "legend" }, [
    el("span", {}, [el("span", { class: "dot todo" }), "Запланировано"]),
    el("span", {}, [el("span", { class: "dot in_progress" }), "В работе"]),
    el("span", {}, [el("span", { class: "dot done" }), "Выполнено"]),
    el("span", {}, [el("span", { class: "dot overdue" }), "Просрочено"]),
    el("span", {}, [el("span", { class: "ghost-key" }), "Повторяющаяся"]),
  ]);

  return el("div", {}, [head, el("div", { class: "cal-wrap" }, [dayHeads, scroll]), legend]);
}

function attachSelection(grid, columns, weekStart) {
  let anchor = null;
  let boxes = [];

  const clearBoxes = () => {
    for (const box of boxes) box.remove();
    boxes = [];
  };

  const slotAt = (dayIndex, offsetY) => {
    const hour = Math.max(0, Math.min(23, Math.floor(offsetY / HOUR_PX)));
    return dayIndex * 24 + hour;
  };

  const paint = (fromIndex, toIndex) => {
    clearBoxes();
    const [start, end] = fromIndex <= toIndex ? [fromIndex, toIndex] : [toIndex, fromIndex];

    for (let day = 0; day < 7; day += 1) {
      const dayStart = day * 24;
      const dayEnd = dayStart + 23;
      if (end < dayStart || start > dayEnd) continue;

      const top = Math.max(start, dayStart) - dayStart;
      const bottom = Math.min(end, dayEnd) - dayStart;

      const box = el("div", {
        class: "cal-sel",
        style: { top: `${top * HOUR_PX}px`, height: `${(bottom - top + 1) * HOUR_PX}px` },
      });
      columns[day].append(box);
      boxes.push(box);
    }
  };

  grid.addEventListener("mousedown", (event) => {
    const column = event.target.closest(".cal-col");
    if (!column || event.target.closest(".cal-event")) return;

    event.preventDefault();
    anchor = slotAt(Number(column.dataset.day), event.offsetY);
    paint(anchor, anchor);
  });

  grid.addEventListener("mousemove", (event) => {
    if (anchor === null) return;
    const column = event.target.closest(".cal-col");
    if (!column) return;

    const rect = column.getBoundingClientRect();
    paint(anchor, slotAt(Number(column.dataset.day), event.clientY - rect.top));
  });

  window.addEventListener("mouseup", (event) => {
    if (anchor === null) return;

    const column = event.target?.closest?.(".cal-col");
    let last = anchor;
    if (column) {
      const rect = column.getBoundingClientRect();
      last = slotAt(Number(column.dataset.day), event.clientY - rect.top);
    }

    const [first, final] = anchor <= last ? [anchor, last] : [last, anchor];
    anchor = null;
    clearBoxes();

    const from = addDays(weekStart, Math.floor(first / 24));
    from.setHours(first % 24, 0, 0, 0);

    const to = addDays(weekStart, Math.floor(final / 24));
    to.setHours((final % 24) + 1, 0, 0, 0);

    openTaskModal(null, {
      start_at: from.toISOString(),
      due_at: to.toISOString(),
      category_id: state.categoryFilter ? Number(state.categoryFilter) : null,
    });
  });
}
