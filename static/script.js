// ─────────────── Resume Parser – Client-Side Logic ───────────────

const uploadZone = document.getElementById("uploadZone");
const fileInput = document.getElementById("fileInput");
const fileInfo = document.getElementById("fileInfo");
const fileName = document.getElementById("fileName");
const fileSize = document.getElementById("fileSize");
const removeBtn = document.getElementById("removeFile");
const parseBtn = document.getElementById("parseBtn");
const statusMsg = document.getElementById("statusMsg");
const resultsSection = document.getElementById("results");
const dataBody = document.getElementById("dataBody");
const downloadBtn = document.getElementById("downloadBtn");

// History elements
const historySection = document.getElementById("historySection");
const historyBody = document.getElementById("historyBody");
const historyCount = document.getElementById("historyCount");
const historyEmpty = document.getElementById("historyEmpty");
const historyTableWrap = document.getElementById("historyTableWrap");
const exportCsvBtn = document.getElementById("exportCsvBtn");

let selectedFile = null;

// ── Drag & Drop ──
uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("dragover");
});

uploadZone.addEventListener("dragleave", () => {
    uploadZone.classList.remove("dragover");
});

uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("dragover");
    const files = e.dataTransfer.files;
    if (files.length > 0) handleFile(files[0]);
});

uploadZone.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) handleFile(fileInput.files[0]);
});

removeBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    clearFile();
});

// ── File Handling ──
function handleFile(file) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
        showStatus("Only PDF files are accepted.", "error");
        return;
    }
    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatSize(file.size);
    fileInfo.classList.add("visible");
    parseBtn.classList.add("visible");
    hideStatus();
    resultsSection.classList.remove("visible");
}

function clearFile() {
    selectedFile = null;
    fileInput.value = "";
    fileInfo.classList.remove("visible");
    parseBtn.classList.remove("visible");
    hideStatus();
    resultsSection.classList.remove("visible");
}

function formatSize(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

// ── Upload & Parse ──
parseBtn.addEventListener("click", async () => {
    if (!selectedFile) return;

    parseBtn.disabled = true;
    parseBtn.classList.add("loading");
    hideStatus();
    resultsSection.classList.remove("visible");

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
        const response = await fetch("/upload", {
            method: "POST",
            body: formData,
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Upload failed");
        }

        showStatus("Resume parsed and saved to database!", "success");
        renderResults(result.data, result.csv_file);
        // Refresh history to show the new record
        loadHistory();
    } catch (err) {
        showStatus(err.message || "Something went wrong.", "error");
    } finally {
        parseBtn.disabled = false;
        parseBtn.classList.remove("loading");
    }
});

// ── Render Results ──
const LABELS = {
    "Name": "👤  Name",
    "Age": "🎂  Age",
    "Email": "📧  Email",
    "Contact Number": "📱  Contact Number",
    "LinkedIn ID": "🔗  LinkedIn ID",
    "Date of Birth": "📅  Date of Birth",
    "Address": "📍  Address",
    "Nationality": "🌍  Nationality",
    "Education": "🎓  Education",
    "Skills": "💡  Skills",
    "Projects": "🚀  Projects",
    "Certifications": "📜  Certifications",
    "Interests": "⭐  Interests",
    "Hobbies": "🎯  Hobbies",
    "Languages Known": "🗣️  Languages Known",
};

function renderResults(data, csvFile) {
    dataBody.innerHTML = "";

    for (const [key, value] of Object.entries(data)) {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        const td = document.createElement("td");

        th.textContent = LABELS[key] || key;

        if (value && value.trim()) {
            td.textContent = value;
        } else {
            td.textContent = "Not found";
            td.classList.add("empty-val");
        }

        tr.appendChild(th);
        tr.appendChild(td);
        dataBody.appendChild(tr);
    }

    downloadBtn.href = `/download/${csvFile}`;
    resultsSection.classList.add("visible");
}

// ── History ──

// Column name → friendly parser key mapping
const COL_TO_KEY = {
    name: "Name",
    age: "Age",
    email: "Email",
    contact_number: "Contact Number",
    linkedin_id: "LinkedIn ID",
    date_of_birth: "Date of Birth",
    address: "Address",
    nationality: "Nationality",
    education: "Education",
    skills: "Skills",
    projects: "Projects",
    certifications: "Certifications",
    interests: "Interests",
    hobbies: "Hobbies",
    languages_known: "Languages Known",
};

async function loadHistory() {
    try {
        const res = await fetch("/history");
        const data = await res.json();
        const resumes = data.resumes || [];

        historyCount.textContent = `${resumes.length} record${resumes.length !== 1 ? "s" : ""}`;

        // Show/hide export button
        if (resumes.length > 0) {
            exportCsvBtn.classList.remove("hidden");
        } else {
            exportCsvBtn.classList.add("hidden");
        }

        if (resumes.length === 0) {
            historyEmpty.style.display = "block";
            historyTableWrap.style.display = "none";
            return;
        }

        historyEmpty.style.display = "none";
        historyTableWrap.style.display = "block";
        historyBody.innerHTML = "";

        resumes.forEach((r, idx) => {
            // Summary row
            const tr = document.createElement("tr");
            tr.classList.add("history-row");
            tr.innerHTML = `
                <td>${r.id}</td>
                <td class="filename-cell" title="${escHtml(r.filename)}">${escHtml(truncate(r.filename, 28))}</td>
                <td>${escHtml(r.name || "—")}</td>
                <td>${escHtml(r.email || "—")}</td>
                <td>${escHtml(r.contact_number || "—")}</td>
                <td>${formatDate(r.uploaded_at)}</td>
                <td class="actions-cell">
                    <button class="btn-icon btn-expand" data-id="${r.id}" title="View details">▼</button>
                    <button class="btn-icon btn-delete" data-id="${r.id}" title="Delete record">🗑️</button>
                </td>
            `;
            historyBody.appendChild(tr);

            // Expandable detail row (hidden by default)
            const detailTr = document.createElement("tr");
            detailTr.classList.add("history-detail");
            detailTr.id = `detail-${r.id}`;
            detailTr.style.display = "none";

            let detailHtml = '<td colspan="7"><div class="detail-grid">';
            for (const [col, key] of Object.entries(COL_TO_KEY)) {
                const val = r[col] || "";
                detailHtml += `
                    <div class="detail-item">
                        <span class="detail-label">${LABELS[key] || key}</span>
                        <span class="detail-value ${val ? '' : 'empty-val'}">${escHtml(val || "Not found")}</span>
                    </div>
                `;
            }
            detailHtml += "</div></td>";
            detailTr.innerHTML = detailHtml;
            historyBody.appendChild(detailTr);
        });

        // Attach event listeners
        historyBody.querySelectorAll(".btn-expand").forEach((btn) => {
            btn.addEventListener("click", () => toggleDetail(btn.dataset.id, btn));
        });

        historyBody.querySelectorAll(".btn-delete").forEach((btn) => {
            btn.addEventListener("click", () => deleteRecord(btn.dataset.id));
        });
    } catch (err) {
        console.error("Failed to load history:", err);
    }
}

function toggleDetail(id, btn) {
    const row = document.getElementById(`detail-${id}`);
    if (!row) return;
    const isOpen = row.style.display !== "none";
    row.style.display = isOpen ? "none" : "table-row";
    btn.textContent = isOpen ? "▼" : "▲";
}

async function deleteRecord(id) {
    if (!confirm("Delete this resume record from the database?")) return;
    try {
        const res = await fetch(`/history/${id}`, { method: "DELETE" });
        if (res.ok) {
            loadHistory();
        }
    } catch (err) {
        console.error("Delete failed:", err);
    }
}

// ── Helpers ──
function escHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

function truncate(str, max) {
    return str.length > max ? str.slice(0, max) + "…" : str;
}

function formatDate(iso) {
    if (!iso) return "—";
    try {
        const d = new Date(iso);
        return d.toLocaleDateString("en-IN", {
            day: "2-digit", month: "short", year: "numeric",
            hour: "2-digit", minute: "2-digit",
        });
    } catch {
        return iso;
    }
}

// ── Status Helpers ──
function showStatus(msg, type) {
    statusMsg.className = `status-msg visible ${type}`;
    statusMsg.innerHTML = `<span>${type === "error" ? "⚠️" : "✅"}</span> ${msg}`;
}

function hideStatus() {
    statusMsg.className = "status-msg";
}

// ── Load history on page load ──
document.addEventListener("DOMContentLoaded", loadHistory);
