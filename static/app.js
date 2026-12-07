const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
const topicGrid = document.querySelector("#topic-grid");
const topicSearch = document.querySelector("#topic-search");
const glossarySearch = document.querySelector("#glossary-search");
const glossaryList = document.querySelector("#glossary-list");
const detailView = document.querySelector("#detail-view");
const topicDetail = document.querySelector("#topic-detail");
const authDialog = document.querySelector("#auth-dialog");
const authForm = document.querySelector("#auth-form");
const accountControls = document.querySelector("#account-controls");
const toast = document.querySelector("#toast");
const homeSections = [
  document.querySelector(".hero"),
  document.querySelector("#explore"),
  document.querySelector("#glossary"),
  document.querySelector("#progress-section"),
  document.querySelector("#about"),
];

let topics = [];
let progress = [];
let signedInUser = null;
let authMode = "login";
let toastTimer;

function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

async function api(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };
  const config = { ...options, method, headers };
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    headers["X-CSRF-Token"] = csrfToken;
  }
  const response = await fetch(path, config);
  let data = {};
  try {
    data = await response.json();
  } catch (_error) {
    data = {};
  }
  if (!response.ok) {
    const error = new Error(data.error || "Something went wrong. Please try again.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 3200);
}

function progressFor(slug) {
  return progress.find((item) => item.slug === slug);
}

function renderTopics(search = "") {
  const query = search.trim().toLowerCase();
  const visibleTopics = topics.filter((topic) =>
    `${topic.title} ${topic.category} ${topic.summary}`.toLowerCase().includes(query)
  );
  document.querySelector("#topic-count").textContent = String(visibleTopics.length).padStart(2, "0");
  document.querySelector("#topic-empty").hidden = visibleTopics.length !== 0;
  if (!visibleTopics.length) {
    topicGrid.innerHTML = "";
    return;
  }
  topicGrid.innerHTML = visibleTopics.map((topic, index) => {
    const saved = progressFor(topic.slug);
    return `
      <button class="topic-card topic-card-${(index % 3) + 1}" type="button" data-slug="${escapeHTML(topic.slug)}">
        <span class="card-topline"><span>${escapeHTML(topic.category)}</span><span>${String(index + 1).padStart(2, "0")}</span></span>
        <span class="card-orbit" aria-hidden="true"><span></span></span>
        <span class="card-title">${escapeHTML(topic.title)}</span>
        <span class="card-summary">${escapeHTML(topic.summary)}</span>
        <span class="card-bottomline"><span>${saved ? `Best score ${saved.best_score}%` : `${escapeHTML(topic.read_time)} read`}</span><span class="card-arrow" aria-hidden="true">&#8599;</span></span>
      </button>`;
  }).join("");
}

function renderGlossary(terms) {
  if (!terms.length) {
    glossaryList.innerHTML = '<p class="empty-state">No terms match that search.</p>';
    return;
  }
  glossaryList.innerHTML = terms.map((term) => `
    <article class="glossary-item">
      <div><h3>${escapeHTML(term.term)}</h3><p>${escapeHTML(term.definition)}</p></div>
      <button class="term-topic-link" type="button" data-slug="${escapeHTML(term.topic_slug)}" aria-label="Open related topic">&#8599;</button>
    </article>`).join("");
}

function relatedButtons(items) {
  if (!items.length) return '<p class="muted-copy">More connections are on the way.</p>';
  return `<div class="related-list">${items.map((item) => `
    <button class="related-link" type="button" data-slug="${escapeHTML(item.slug)}">
      <span><small>${escapeHTML(item.category)}</small><strong>${escapeHTML(item.title)}</strong></span>
      <span aria-hidden="true">&#8599;</span>
    </button>`).join("")}</div>`;
}

function renderQuiz(quiz) {
  return `
    <section class="quiz-panel" aria-labelledby="quiz-title">
      <div class="quiz-heading"><span class="quiz-index">CHECK YOUR UNDERSTANDING</span><span class="quiz-mark" aria-hidden="true">?</span></div>
      <h2 id="quiz-title">A quick field check.</h2>
      <p class="quiz-intro">Choose one answer for each question. Sign in to keep your best score.</p>
      <form class="quiz-form" id="quiz-form">
        ${quiz.map((item, index) => `
          <fieldset class="quiz-question" data-question-id="${item.id}">
            <legend><span class="question-number">${String(index + 1).padStart(2, "0")}</span>${escapeHTML(item.question)}</legend>
            <div class="answer-options">${item.options.map((option, optionIndex) => `
              <label class="answer-option"><input type="radio" name="question_${item.id}" value="${optionIndex}" required><span>${escapeHTML(option)}</span></label>
            `).join("")}</div>
          </fieldset>`).join("")}
        <button class="button button-primary" type="submit">Check answers <span aria-hidden="true">&#8594;</span></button>
      </form>
      <div id="quiz-results" class="quiz-results" aria-live="polite"></div>
    </section>`;
}

function renderTopic(topic) {
  const article = `
    <article class="topic-article" data-topic-slug="${escapeHTML(topic.slug)}">
      <div class="article-kicker"><span>${escapeHTML(topic.category)}</span><span>${escapeHTML(topic.level)}</span><span>${escapeHTML(topic.read_time)} read</span></div>
      <h1>${escapeHTML(topic.title)}<span class="title-period">.</span></h1>
      <p class="article-summary">${escapeHTML(topic.summary)}</p>
      <div class="key-idea"><span class="key-idea-label">THE BIG IDEA</span><p>${escapeHTML(topic.key_idea)}</p></div>
      <div class="article-layout">
        <div class="article-main">
          <section class="reading-section" aria-labelledby="field-note-title">
            <div class="reading-label"><span>FIELD NOTE</span><span>AA / ${escapeHTML(topic.slug.toUpperCase())}</span></div>
            <h2 id="field-note-title">A place to begin.</h2>
            ${topic.paragraphs.map((paragraph) => `<p>${escapeHTML(paragraph)}</p>`).join("")}
          </section>
          ${renderQuiz(topic.quiz)}
        </div>
        <aside class="article-aside">
          <section class="aside-block"><p class="eyebrow">Follow the thread</p><h2>Connected ideas</h2>${relatedButtons(topic.related)}</section>
          <section class="aside-block resource-block"><p class="eyebrow">Go a little further</p><h2>Trusted sources</h2><div class="resource-list">${topic.resources.map((resource) => `
            <a class="resource-link" href="${escapeHTML(resource.url)}" target="_blank" rel="noopener noreferrer"><span>${escapeHTML(resource.label)}</span><span aria-hidden="true">&#8599;</span></a>
          `).join("")}</div><p class="source-note">External links open NASA or NIST learning resources.</p></section>
        </aside>
      </div>
    </article>`;
  topicDetail.innerHTML = article;
  homeSections.forEach((section) => { section.hidden = true; });
  detailView.hidden = false;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function openTopic(slug) {
  try {
    const data = await api(`/api/topics/${encodeURIComponent(slug)}`);
    renderTopic(data.topic);
  } catch (error) {
    showToast(error.message);
  }
}

function closeTopic() {
  detailView.hidden = true;
  homeSections.forEach((section) => { section.hidden = false; });
  renderProgress(); // The progress section should only reappear for a signed-in user.
  window.scrollTo({ top: document.querySelector("#explore").offsetTop - 80, behavior: "smooth" });
}

function renderProgress() {
  const section = document.querySelector("#progress-section");
  // Show progress only to a signed-in user, and only on the home view (not under a topic page).
  section.hidden = !signedInUser || !detailView.hidden;
  if (!signedInUser) return;
  if (!progress.length) {
    document.querySelector("#progress-list").innerHTML = '<p class="empty-state">Your field notes are empty. Complete a quiz to save your first score.</p>';
    return;
  }
  document.querySelector("#progress-list").innerHTML = progress.map((item) => `
    <button class="progress-item" type="button" data-slug="${escapeHTML(item.slug)}">
      <span><small>${escapeHTML(item.title)}</small><strong>${item.best_score}%</strong></span>
      <span>${item.attempts} ${item.attempts === 1 ? "attempt" : "attempts"}</span>
      <span class="card-arrow" aria-hidden="true">&#8599;</span>
    </button>`).join("");
}

function renderAccountControls() {
  if (!signedInUser) {
    accountControls.innerHTML = `
      <button class="button button-quiet" id="sign-in-button" type="button">Sign in</button>
      <button class="button button-small" id="create-account-button" type="button">Create account</button>`;
    return;
  }
  accountControls.innerHTML = `
    <span class="signed-in-label">Hi, ${escapeHTML(signedInUser.username)}</span>
    <button class="button button-quiet" id="progress-button" type="button">My progress</button>
    <button class="button button-small" id="sign-out-button" type="button">Sign out</button>`;
}

async function refreshAccount() {
  try {
    const data = await api("/api/me");
    signedInUser = data.user;
    if (signedInUser) {
      const saved = await api("/api/progress");
      progress = saved.progress;
    } else {
      progress = [];
    }
    renderAccountControls();
    renderProgress();
    renderTopics(topicSearch.value);
  } catch (_error) {
    signedInUser = null;
    progress = [];
    renderAccountControls();
    renderProgress();
  }
}

function setAuthMode(mode) {
  authMode = mode;
  const registering = mode === "register";
  document.querySelector("#auth-title").textContent = registering ? "Make this your archive." : "Welcome back.";
  document.querySelector("#auth-description").textContent = registering
    ? "Create a simple account to save your learning progress."
    : "Sign in to save your learning progress.";
  document.querySelector("#auth-submit").textContent = registering ? "Create account" : "Sign in";
  document.querySelector("#auth-switch-label").textContent = registering ? "Already have an account?" : "New to AstroArchive?";
  document.querySelector("#auth-switch").textContent = registering ? "Sign in" : "Create an account";
  document.querySelector("#password-input").autocomplete = registering ? "new-password" : "current-password";
  document.querySelector("#auth-error").hidden = true;
}

function openAuth(mode = "login") {
  setAuthMode(mode);
  if (!authDialog.open) authDialog.showModal();
  window.setTimeout(() => document.querySelector("#username-input").focus(), 20);
}

async function loadGlossary(query = "") {
  try {
    const data = await api(`/api/glossary?q=${encodeURIComponent(query)}`);
    renderGlossary(data.terms);
  } catch (error) {
    glossaryList.innerHTML = `<p class="empty-state">${escapeHTML(error.message)}</p>`;
  }
}

async function loadLibrary() {
  try {
    const data = await api("/api/topics");
    topics = data.topics;
    renderTopics();
    await loadGlossary();
    await refreshAccount();
  } catch (error) {
    topicGrid.innerHTML = `<p class="empty-state">The library could not load. ${escapeHTML(error.message)}</p>`;
  }
}

let glossaryTimer;
topicSearch.addEventListener("input", () => renderTopics(topicSearch.value));
glossarySearch.addEventListener("input", () => {
  window.clearTimeout(glossaryTimer);
  glossaryTimer = window.setTimeout(() => loadGlossary(glossarySearch.value), 180);
});

topicGrid.addEventListener("click", (event) => {
  const card = event.target.closest("[data-slug]");
  if (card) openTopic(card.dataset.slug);
});

glossaryList.addEventListener("click", (event) => {
  const link = event.target.closest("[data-slug]");
  if (link) openTopic(link.dataset.slug);
});

topicDetail.addEventListener("click", (event) => {
  const link = event.target.closest("[data-slug]");
  if (link) openTopic(link.dataset.slug);
});

document.querySelector("#progress-list").addEventListener("click", (event) => {
  const item = event.target.closest("[data-slug]");
  if (item) openTopic(item.dataset.slug);
});

document.querySelector("#back-to-library").addEventListener("click", closeTopic);

accountControls.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.id === "sign-in-button") openAuth("login");
  if (button.id === "create-account-button") openAuth("register");
  if (button.id === "progress-button") {
    if (!detailView.hidden) closeTopic(); // Leave the topic page first.
    document.querySelector("#progress-section").hidden = false;
    document.querySelector("#progress-section").scrollIntoView({ behavior: "smooth" });
  }
  if (button.id === "sign-out-button") {
    try {
      await api("/api/auth/logout", { method: "POST", body: JSON.stringify({}) });
      signedInUser = null;
      progress = [];
      renderAccountControls();
      renderProgress();
      renderTopics(topicSearch.value);
      showToast("You have signed out.");
    } catch (error) {
      showToast(error.message);
    }
  }
});

document.querySelector("#close-auth").addEventListener("click", () => authDialog.close());
document.querySelector("#auth-switch").addEventListener("click", () => {
  setAuthMode(authMode === "login" ? "register" : "login");
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const errorBox = document.querySelector("#auth-error");
  errorBox.hidden = true;
  const payload = {
    username: document.querySelector("#username-input").value,
    password: document.querySelector("#password-input").value,
  };
  try {
    const data = await api(`/api/auth/${authMode}`, { method: "POST", body: JSON.stringify(payload) });
    signedInUser = data.user;
    authForm.reset();
    authDialog.close();
    await refreshAccount();
    showToast(authMode === "register" ? "Your account is ready." : "Welcome back.");
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.hidden = false;
  }
});

topicDetail.addEventListener("submit", async (event) => {
  if (event.target.id !== "quiz-form") return;
  event.preventDefault();
  const form = event.target;
  const topicSlug = topicDetail.querySelector(".topic-article").dataset.topicSlug;
  const answers = [...form.querySelectorAll(".quiz-question")].map((question) => {
    const selected = question.querySelector("input:checked");
    return { question_id: Number(question.dataset.questionId), choice: selected ? Number(selected.value) : -1 };
  });
  if (answers.some((answer) => answer.choice < 0)) {
    showToast("Choose one answer for each question first.");
    return;
  }
  try {
    const result = await api(`/api/topics/${encodeURIComponent(topicSlug)}/quiz`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
    const resultsBox = document.querySelector("#quiz-results");
    resultsBox.innerHTML = `
      <div class="score-summary"><span class="score-number">${result.score}%</span><span>${result.correct_count} of ${result.total} correct</span></div>
      <div class="feedback-list">${result.feedback.map((item) => `
        <div class="feedback-item ${item.correct ? "is-correct" : "is-incorrect"}">
          <strong>${item.correct ? "Correct" : "Review this idea"}: ${escapeHTML(item.question)}</strong>
          <p>${item.correct ? "You chose the right answer." : `Answer: ${escapeHTML(item.correct_answer)}.`} ${escapeHTML(item.explanation)}</p>
        </div>`).join("")}</div>
      ${result.saved
        ? '<p class="save-note">Your best score is saved to your account.</p>'
        : '<button type="button" class="save-note save-note-action">Sign in or create an account, then retake this quiz to save a score.</button>'}`;
    if (result.saved) {
      const saved = await api("/api/progress");
      progress = saved.progress;
      renderProgress();
      renderTopics(topicSearch.value);
    }
  } catch (error) {
    showToast(error.message);
  }
});

topicDetail.addEventListener("click", (event) => {
  if (event.target.closest(".save-note-action")) openAuth("register");
});

document.addEventListener("keydown", (event) => {
  if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
    event.preventDefault();
    topicSearch.focus();
  }
});

loadLibrary();
