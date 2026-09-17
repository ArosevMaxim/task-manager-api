import * as api from "./api.js";

export const STATUS_ORDER = ["todo", "in_progress", "done"];

export const VISUAL_LABEL = {
  todo: "Запланировано",
  in_progress: "В работе",
  done: "Выполнено",
  overdue: "Просрочено",
};

export const WEEKDAYS = [
  "понедельник",
  "вторник",
  "среду",
  "четверг",
  "пятницу",
  "субботу",
  "воскресенье",
];

export const state = {
  user: null,
  view: "list",
  categories: [],
  tasks: [],
  rules: [],
  stats: { todo: 0, in_progress: 0, done: 0, overdue: 0, total: 0 },
  categoryFilter: "",
  statusFilter: "",
  weekStart: startOfWeek(new Date()),
};

const listeners = new Set();

export function subscribe(fn) {
  listeners.add(fn);
}

function notify() {
  for (const fn of listeners) fn();
}

export function visualState(task) {
  if (task.status === "done") return "done";
  if (task.is_overdue) return "overdue";
  return task.status;
}

/** Состояние по времени: для задач с запланированным окном. */
export function timedState(task, from, to) {
  if (task.status === "done") return "done";
  const now = Date.now();
  if (to && to.getTime() < now) return "overdue";
  if (from && from.getTime() <= now) return "in_progress";
  return "todo";
}

export function startOfWeek(date) {
  const result = new Date(date);
  result.setHours(0, 0, 0, 0);
  result.setDate(result.getDate() - ((result.getDay() + 6) % 7));
  return result;
}

export function addDays(date, days) {
  const result = new Date(date);
  result.setDate(result.getDate() + days);
  return result;
}

export function sameDay(a, b) {
  return (
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  );
}

export function formatTime(date) {
  return date.toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
}

export function formatWhen(value) {
  const date = new Date(value);
  const withYear = date.getFullYear() !== new Date().getFullYear();
  return date.toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "short",
    ...(withYear ? { year: "numeric" } : {}),
  });
}

export function pad2(value) {
  return String(value).padStart(2, "0");
}

/**
 * Правила хранятся на сервере в UTC, а человек задаёт время в своей зоне.
 * Перевод делаем через конкретную дату, чтобы вместе со временем сдвинулся
 * и день недели, если переход через полночь.
 */
export function ruleScheduleToUtc({ frequency, weekday, dayOfMonth, hour, minute }) {
  const moment = new Date();
  moment.setSeconds(0, 0);

  if (frequency === "weekly") {
    const target = addDays(startOfWeek(moment), weekday);
    target.setHours(hour, minute, 0, 0);
    return {
      hour: target.getUTCHours(),
      minute: target.getUTCMinutes(),
      weekday: (target.getUTCDay() + 6) % 7,
    };
  }

  if (frequency === "monthly") {
    const target = new Date(moment);
    target.setDate(dayOfMonth);
    target.setHours(hour, minute, 0, 0);
    const utcDay = target.getUTCDate();
    return {
      hour: target.getUTCHours(),
      minute: target.getUTCMinutes(),
      day_of_month: utcDay >= 1 && utcDay <= 28 ? utcDay : dayOfMonth,
    };
  }

  const target = new Date(moment);
  target.setHours(hour, minute, 0, 0);
  return { hour: target.getUTCHours(), minute: target.getUTCMinutes() };
}

export function ruleLocalTime(rule) {
  const moment = new Date();
  const utc = new Date(
    Date.UTC(
      moment.getUTCFullYear(),
      moment.getUTCMonth(),
      moment.getUTCDate(),
      rule.hour,
      rule.minute
    )
  );
  return { hour: utc.getHours(), minute: utc.getMinutes() };
}

export function describeRule(rule) {
  const local = ruleLocalTime(rule);
  const time = `${pad2(local.hour)}:${pad2(local.minute)}`;
  if (rule.frequency === "weekly") return `каждую неделю в ${WEEKDAYS[rule.weekday]}, ${time}`;
  if (rule.frequency === "monthly") return `каждый месяц ${rule.day_of_month} числа, ${time}`;
  return `каждый день в ${time}`;
}

export function toLocalInput(value) {
  if (!value) return "";
  const date = new Date(value);
  return (
    `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}` +
    `T${pad2(date.getHours())}:${pad2(date.getMinutes())}`
  );
}

export function fromLocalInput(value) {
  return value ? new Date(value).toISOString() : null;
}

export async function loadAll() {
  const params = {};
  if (state.statusFilter) params.status = state.statusFilter;
  if (state.categoryFilter) params.category_id = state.categoryFilter;

  const [categories, tasks, stats, rules] = await Promise.all([
    api.listCategories(),
    api.listTasks(params),
    api.taskStats(),
    api.listRules(),
  ]);

  state.categories = categories;
  state.tasks = tasks;
  state.stats = stats;
  state.rules = rules;
  notify();
}

export function categoryName(id) {
  return state.categories.find((category) => category.id === id)?.name ?? null;
}
