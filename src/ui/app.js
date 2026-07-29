const POLL_INTERVAL = 250;
const ACTIVE = ["downloading", "processing"];

const form = document.getElementById("form");
const urlInput = document.getElementById("url");
const urlError = document.getElementById("url-error");
const pathElement = document.getElementById("path");
const taskList = document.getElementById("tasks");
const emptyMessage = document.getElementById("empty");
const clearButton = document.getElementById("clear");
const template = document.getElementById("task-template");
const playlistDialog = document.getElementById("playlist-dialog");
const updateDialog = document.getElementById("update-dialog");
const updateTitle = document.getElementById("update-title");
const updateMessage = document.getElementById("update-message");
const updateBar = document.getElementById("update-bar");
const updateActions = document.getElementById("update-actions");
const updateLater = document.getElementById("update-later");
const updateInstall = document.getElementById("update-install");

let timer = null;

function isPlaylist(rawUrl) {
  const url = new URL(rawUrl);
  if (!/(^|\.)youtube\.com$/.test(url.hostname)) return false;
  const [, section, id] = url.pathname.split("/");
  if (section === "watch") return !url.searchParams.get("v");
  return !(["shorts", "live", "embed"].includes(section) && id);
}

function confirmPlaylist() {
  playlistDialog.returnValue = "cancel";
  playlistDialog.showModal();
  return new Promise((resolve) => {
    playlistDialog.addEventListener(
      "close",
      () => resolve(playlistDialog.returnValue === "confirm"),
      { once: true },
    );
  });
}

function statusText(task) {
  if (task.status === "processing") return "Processing";
  if (task.status === "done") return "Completed";
  if (task.status === "error") return `Failed. ${task.error}`;
  return task.percent === null ? "Preparing" : `${task.percent.toFixed(1)}%`;
}

function renderTask(item, task) {
  const waiting =
    task.status === "processing" ||
    (task.status === "downloading" && task.percent === null);
  item.className = waiting ? "waiting" : task.status;
  const title = item.querySelector(".task-title");
  title.textContent = task.title;
  title.title = task.title;
  item.querySelector(".task-format").textContent = task.format;
  item.querySelector(".task-status").textContent = statusText(task);
  item.querySelector(".bar div").style.width = waiting
    ? ""
    : `${task.percent ?? 0}%`;
}

function render({ output_path: outputPath, tasks }) {
  pathElement.textContent = outputPath;
  pathElement.title = outputPath;
  while (taskList.children.length > tasks.length) taskList.lastChild.remove();
  while (taskList.children.length < tasks.length) {
    taskList.append(template.content.firstElementChild.cloneNode(true));
  }
  tasks.forEach((task, index) => renderTask(taskList.children[index], task));
  emptyMessage.hidden = tasks.length > 0;
  clearButton.hidden = tasks.every((task) => ACTIVE.includes(task.status));
}

async function refresh() {
  clearTimeout(timer);
  const state = await window.pywebview.api.get_state();
  render(state);
  clearTimeout(timer);
  if (state.tasks.some((task) => ACTIVE.includes(task.status))) {
    timer = setTimeout(refresh, POLL_INTERVAL);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const url = urlInput.value.match(/https?:\/\/\S+/)?.[0];
  const valid = Boolean(url) && URL.canParse(url);
  urlError.hidden = valid;
  if (!valid) {
    urlInput.focus();
    return;
  }
  if (isPlaylist(url) && !(await confirmPlaylist())) return;
  urlInput.value = "";
  await window.pywebview.api.start_download(url, form.elements.format.value);
  await refresh();
});

urlInput.addEventListener("input", () => {
  urlError.hidden = true;
});

document.getElementById("choose").addEventListener("click", async () => {
  await window.pywebview.api.choose_folder();
  await refresh();
});

document.getElementById("open").addEventListener("click", () => {
  window.pywebview.api.open_folder();
});

clearButton.addEventListener("click", async () => {
  await window.pywebview.api.clear_finished();
  await refresh();
});

async function checkUpdate() {
  const update = await window.pywebview.api.check_update();
  if (!update || taskList.children.length > 0) return;
  updateMessage.textContent = `Version ${update.latest} is ready to download. You are using version ${update.current}.`;
  updateDialog.showModal();
}

async function showUpdateProgress() {
  const percent = await window.pywebview.api.get_update_progress();
  updateBar.firstElementChild.style.width = `${percent}%`;
  updateMessage.textContent =
    percent < 100
      ? `Downloading ${Math.floor(percent)}%`
      : "Restarting Downloader";
}

updateInstall.addEventListener("click", async () => {
  updateDialog.closedBy = "none";
  updateTitle.textContent = "Updating Downloader";
  updateMessage.textContent = "Downloading 0%";
  updateBar.hidden = false;
  updateActions.hidden = true;
  const progressTimer = setInterval(showUpdateProgress, POLL_INTERVAL);
  const error = await window.pywebview.api.install_update();
  clearInterval(progressTimer);
  if (!error) return;
  updateDialog.closedBy = "closerequest";
  updateTitle.textContent = "Update failed";
  updateMessage.textContent = `${error}. You can keep using the current version.`;
  updateBar.hidden = true;
  updateActions.hidden = false;
  updateInstall.hidden = true;
  updateLater.textContent = "Close";
  updateLater.focus();
});

window.addEventListener("pywebviewready", () => {
  refresh();
  checkUpdate();
});
