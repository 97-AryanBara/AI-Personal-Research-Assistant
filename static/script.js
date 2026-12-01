
// ==========================================
// AI PERSONAL RESEARCH ASSISTANT
// Frontend application
// ==========================================


// SESSION MANAGEMENT

let sessionId = localStorage.getItem("research_session_id");

if (!sessionId) {
    sessionId = crypto.randomUUID();
    localStorage.setItem("research_session_id", sessionId);
}


// ELEMENT REFERENCES

const queryInput = document.getElementById("query");
const researchButton = document.getElementById("researchButton");
const welcomeScreen = document.getElementById("welcome");
const loadingSection = document.getElementById("loadingSection");
const loadingText = document.getElementById("loadingText");
const submittedQuery = document.getElementById("submittedQuery");
const queryText = document.getElementById("queryText");
const answerElement = document.getElementById("answer");
const uploadStatus = document.getElementById("uploadStatus");


// ==========================================
// PANEL NAVIGATION
// ==========================================

function showPanel(panelId, button) {

    document.querySelectorAll(".workspace-panel").forEach(panel => {
        panel.classList.remove("active");
    });

    const selectedPanel = document.getElementById(panelId);

    if (selectedPanel) {
        selectedPanel.classList.add("active");
    }

    document.querySelectorAll(".nav-item").forEach(item => {
        item.classList.remove("active");
    });

    if (button) {
        button.classList.add("active");
    }

    welcomeScreen.classList.add("hidden");
}


// ==========================================
// NEW RESEARCH
// ==========================================

function newResearch() {

    queryInput.value = "";

    answerElement.innerHTML = "";

    queryText.textContent = "";
    submittedQuery.classList.add("hidden");

    loadingSection.classList.add("hidden");
    welcomeScreen.classList.remove("hidden");

    document.querySelectorAll(".workspace-panel").forEach(panel => {
        panel.classList.remove("active");
    });

    document.querySelectorAll(".nav-item").forEach(item => {
        item.classList.remove("active");
    });

    uploadStatus.textContent = "";

    queryInput.focus();
}


// ==========================================
// MARKDOWN RENDERING
// ==========================================

function renderReport(markdown) {

    if (
        typeof marked === "undefined" ||
        typeof DOMPurify === "undefined"
    ) {
        answerElement.textContent = markdown;

        console.error(
            "Markdown libraries unavailable. Check internet or CDN access."
        );

        return;
    }

    const cleanMarkdown = String(markdown || "").replace(
        /\\([#*_`~])/g,
        "$1"
    );

    const html = marked.parse(cleanMarkdown, {
        gfm: true,
        breaks: true
    });

    answerElement.innerHTML = DOMPurify.sanitize(html);
}


// ==========================================
// RESEARCH SUBMISSION
// ==========================================

async function research() {

    const query = queryInput.value.trim();

    if (!query) {
        queryInput.focus();
        return;
    }

    // Show the submitted query above the report.
    queryText.textContent = query;
    submittedQuery.classList.remove("hidden");

    // Clear the bottom query bar immediately.
    queryInput.value = "";
    queryInput.style.height = "auto";

    // Open the report panel.
    welcomeScreen.classList.add("hidden");

    document.querySelectorAll(".workspace-panel").forEach(panel => {
        panel.classList.remove("active");
    });

    document.getElementById("report").classList.add("active");

    document.querySelectorAll(".nav-item").forEach(item => {
        item.classList.remove("active");
    });

    const reportNav = document.querySelector(
        '.nav-item[onclick*="showPanel(\'report\'"]'
    );

    if (reportNav) {
        reportNav.classList.add("active");
    }

    // Clear the previous report and show loading.
    answerElement.innerHTML = "";

    loadingSection.classList.remove("hidden");
    loadingText.textContent = "Preparing research agents...";

    researchButton.disabled = true;

    // Clear old agent and source information.
    document.getElementById("agentStatus").innerHTML =
        '<p class="empty-message">Research is in progress...</p>';

    document.getElementById("sourcesList").innerHTML =
        '<p class="empty-message">Collecting sources...</p>';

    try {

        loadingText.textContent = "Searching for relevant information...";

        const response = await fetch("/research", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                query: query,
                session_id: sessionId
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || result.error || "Research request failed."
            );
        }

        // Display the research report.
        renderReport(result.answer || "No report was returned.");

        // Display research metadata.
        if (result.retrieved_chunks !== undefined) {

            const metadata = document.createElement("p");

            metadata.className = "report-metadata";

            metadata.textContent =
                "Document chunks retrieved: " + result.retrieved_chunks;

            answerElement.appendChild(metadata);
        }

        // Display sources and agent results.
        displaySources(result.sources || []);
        displayAgents(result.agents || []);

        // Refresh conversation history.
        await loadHistory();

    } catch (error) {

        console.error("Research error:", error);

        answerElement.textContent =
            "An error occurred while generating your research report.\n\n" +
            error.message;

        document.getElementById("agentStatus").innerHTML =
            '<p class="empty-message">Research could not be completed.</p>';

        document.getElementById("sourcesList").innerHTML =
            '<p class="empty-message">No sources available.</p>';

    } finally {

        loadingSection.classList.add("hidden");
        researchButton.disabled = false;
        queryInput.focus();

    }
}


// ==========================================
// PDF UPLOAD
// ==========================================

async function uploadPDF() {

    const fileInput = document.getElementById("pdf");
    const file = fileInput.files[0];

    if (!file) {
        return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {

        uploadStatus.textContent = "Please select a PDF file.";
        fileInput.value = "";

        return;
    }

    const formData = new FormData();

    formData.append("file", file);

    uploadStatus.textContent = "Uploading " + file.name + "...";

    try {

        const response = await fetch(
            "/upload?session_id=" + encodeURIComponent(sessionId),
            {
                method: "POST",
                body: formData
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || result.error || "PDF upload failed."
            );
        }

        const pageCount =
            result.pages ??
            result.page_count ??
            "Unknown";

        const chunkCount =
            result.chunks ??
            result.chunks_indexed ??
            result.indexed_chunks ??
            "Unknown";

        uploadStatus.textContent =
            "Uploaded " + file.name +
            " | Pages: " + pageCount +
            " | Chunks indexed: " + chunkCount;

    } catch (error) {

        console.error("PDF upload error:", error);

        uploadStatus.textContent =
            "Upload failed: " + error.message;

    } finally {

        fileInput.value = "";

    }
}


// ==========================================
// DISPLAY SOURCES
// ==========================================

function displaySources(sources) {

    const container = document.getElementById("sourcesList");

    container.innerHTML = "";

    if (!Array.isArray(sources) || sources.length === 0) {

        container.innerHTML =
            '<p class="empty-message">No external sources were returned.</p>';

        return;
    }

    sources.forEach((source, index) => {

        const card = document.createElement("div");
        card.className = "source-card";

        const title = document.createElement("div");
        title.className = "source-title";

        const sourceTitle =
            source.title ||
            source.filename ||
            source.name ||
            "Source " + (index + 1);

        title.textContent = sourceTitle;

        const description = document.createElement("div");
        description.className = "source-description";

        description.textContent =
            source.snippet ||
            source.content ||
            source.description ||
            source.text ||
            (
                source.page
                    ? "Document page: " + source.page
                    : "Research reference"
            );

        card.appendChild(title);
        card.appendChild(description);

        const url =
            source.url ||
            source.link ||
            source.source_url;

        if (typeof url === "string" && url) {

            try {

                const parsedUrl = new URL(url);

                if (
                    parsedUrl.protocol === "http:" ||
                    parsedUrl.protocol === "https:"
                ) {

                    const link = document.createElement("a");

                    link.href = parsedUrl.href;
                    link.target = "_blank";
                    link.rel = "noopener noreferrer";
                    link.textContent = "Open source";

                    card.appendChild(link);
                }

            } catch (error) {
                console.warn("Invalid source URL:", url);
            }
        }

        container.appendChild(card);

    });
}


// ==========================================
// DISPLAY RESEARCH AGENTS
// ==========================================

function displayAgents(agents) {

    const container = document.getElementById("agentStatus");

    container.innerHTML = "";

    if (!Array.isArray(agents) || agents.length === 0) {

        container.innerHTML =
            '<p class="empty-message">No agent information returned.</p>';

        return;
    }

    agents.forEach(agent => {

        const card = document.createElement("div");
        card.className = "agent-card";

        const information = document.createElement("div");

        const name = document.createElement("div");
        name.className = "agent-name";

        const agentName =
            typeof agent === "string"
                ? agent
                : agent.name || agent.agent || "Research Agent";

        name.textContent = agentName;

        const description = document.createElement("div");
        description.className = "agent-description";

        description.textContent =
            typeof agent === "string"
                ? "Research task"
                : agent.description || agent.message || "Research task completed";

        information.appendChild(name);
        information.appendChild(description);

        const badge = document.createElement("span");
        badge.className = "agent-badge";

        const status =
            typeof agent === "string"
                ? "Completed"
                : agent.status || "Completed";

        badge.textContent = status;

        card.appendChild(information);
        card.appendChild(badge);

        container.appendChild(card);

    });
}


// ==========================================
// CONVERSATION HISTORY
// ==========================================

async function loadHistory() {

    const container = document.getElementById("history");

    try {

        const response = await fetch(
            "/history/" + encodeURIComponent(sessionId)
        );

        if (!response.ok) {
            throw new Error("Could not load conversation history.");
        }

        const result = await response.json();

        const history = Array.isArray(result)
            ? result
            : result.history || result.messages || [];

        displayHistory(history);

    } catch (error) {

        console.error("History error:", error);

        container.innerHTML =
            '<p class="empty-message">Conversation history could not be loaded.</p>';

    }
}


function displayHistory(history) {

    const container = document.getElementById("history");

    container.innerHTML = "";

    if (!Array.isArray(history) || history.length === 0) {

        container.innerHTML =
            '<p class="empty-message">No conversation history yet.</p>';

        return;
    }

    history.forEach(message => {

        const item = document.createElement("div");
        item.className = "history-item";

        const role = document.createElement("div");
        role.className = "history-role";

        role.textContent = message.role || "Message";

        const content = document.createElement("div");
        content.className = "history-content";

        content.textContent =
            message.content || message.text || "";

        item.appendChild(role);
        item.appendChild(content);

        container.appendChild(item);

    });
}


// ==========================================
// CLEAR CONVERSATION HISTORY
// ==========================================

async function clearHistory() {

    const confirmed = confirm(
        "Are you sure you want to clear this conversation history?"
    );

    if (!confirmed) {
        return;
    }

    try {

        const response = await fetch(
            "/history/" + encodeURIComponent(sessionId),
            {
                method: "DELETE"
            }
        );

        if (!response.ok) {
            throw new Error("Could not clear conversation history.");
        }

        answerElement.innerHTML = "";

        submittedQuery.classList.add("hidden");
        queryText.textContent = "";

        document.getElementById("agentStatus").innerHTML =
            '<p class="empty-message">No research activity yet.</p>';

        document.getElementById("sourcesList").innerHTML =
            '<p class="empty-message">No sources available yet.</p>';

        await loadHistory();

        newResearch();

    } catch (error) {

        alert("Unable to clear history: " + error.message);

        console.error(error);

    }
}


// ==========================================
// TEXTAREA AUTO RESIZE
// ==========================================

queryInput.addEventListener("input", function () {

    this.style.height = "auto";

    this.style.height = Math.min(this.scrollHeight, 140) + "px";

});


// ==========================================
// KEYBOARD SHORTCUTS
// ==========================================

queryInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        research();

    }

});


// ==========================================
// INITIALIZE APPLICATION
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    loadHistory();

});
