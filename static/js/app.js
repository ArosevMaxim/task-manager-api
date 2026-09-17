import * as api from "./api.js";
import { loadAll, state, subscribe } from "./state.js";
import { closeModal, el, guard, toast } from "./ui.js";
import { renderBoard } from "./views/board.js";
import { renderCalendar } from "./views/calendar.js";
import { renderList } from "./views/list.js";

const $ = (id) => document.getElementById(id);

function showGate() {
  closeModal();
  $("app").classList.add("hidden");
  $("gate").classList.remove("hidden");
  $("password").value = "";
}

async function start() {
  const user = await api.me();
  state.user = user;
  $("who").textContent = user.email;
  $("gate").classList.add("hidden");
  $("app").classList.remove("hidden");
  await loadAll();
}

api.setUnauthorizedHandler(showGate);

$("btn-login").onclick = () =>
  guard(async () => {
    await api.login($("email").value.trim(), $("password").value);
    await start();
  });

$("btn-register").onclick = () =>
  guard(async () => {
    const email = $("email").value.trim();
    const password = $("password").value;
    await api.register(email, password);
    await api.login(email, password);
    await start();
  });

$("password").onkeydown = (event) => {
  if (event.key === "Enter") $("btn-login").click();
};

$("btn-logout").onclick = () => {
  api.setToken(null);
  showGate();
};

$("tabs").onclick = (event) => {
  const button = event.target.closest("button");
  if (!button) return;

  state.view = button.dataset.view;
  for (const tab of $("tabs").children) tab.classList.toggle("active", tab === button);
  renderView();
};

function renderView() {
  const host = $("view");
  host.textContent = "";

  if (state.view === "board") host.append(renderBoard());
  else if (state.view === "calendar") host.append(renderCalendar(renderView));
  else host.append(renderList());
}

function renderCategories() {
  const list = $("cats");
  list.textContent = "";

  const rows = [{ id: "", name: "Все задачи" }, ...state.categories];

  for (const category of rows) {
    list.append(
      el("li", {
        class: `cat-item${String(state.categoryFilter) === String(category.id) ? " active" : ""}`,
      }, [
        el("button", {
          text: category.name,
          onclick: () =>
            guard(async () => {
              state.categoryFilter = category.id;
              await loadAll();
            }),
        }),
        category.id !== ""
          ? el("button", {
              class: "icon-btn cat-del",
              text: "×",
              title: `Удалить категорию «${category.name}»`,
              onclick: () =>
                guard(async () => {
                  await api.deleteCategory(category.id);
                  if (String(state.categoryFilter) === String(category.id)) {
                    state.categoryFilter = "";
                  }
                  await loadAll();
                  toast("Категория удалена. Задачи остались.");
                }),
            })
          : null,
      ])
    );
  }
}

function renderStats() {
  $("n-todo").textContent = state.stats.todo;
  $("n-progress").textContent = state.stats.in_progress;
  $("n-done").textContent = state.stats.done;
  $("n-overdue").textContent = state.stats.overdue;
}

const openCategoryForm = () => {
  $("btn-add-cat").classList.add("hidden");
  $("cat-form").classList.remove("hidden");
  $("cat-name").value = "";
  $("cat-name").focus();
};

const closeCategoryForm = () => {
  $("cat-form").classList.add("hidden");
  $("btn-add-cat").classList.remove("hidden");
};

const saveCategory = () =>
  guard(async () => {
    const name = $("cat-name").value.trim();
    if (!name) {
      $("cat-name").focus();
      return;
    }
    await api.createCategory(name);
    closeCategoryForm();
    await loadAll();
  });

$("btn-add-cat").onclick = openCategoryForm;
$("cat-ok").onclick = saveCategory;
$("cat-cancel").onclick = closeCategoryForm;
$("cat-name").onkeydown = (event) => {
  if (event.key === "Enter") saveCategory();
  if (event.key === "Escape") closeCategoryForm();
};

subscribe(() => {
  renderCategories();
  renderStats();
  renderView();
});

if (api.getToken()) {
  start().catch(showGate);
}
