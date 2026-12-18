const API_BASE = "/api";

const form = document.getElementById("student-form");
const recordIdInput = document.getElementById("record-id");
const studentIdInput = document.getElementById("student-id");
const fullNameInput = document.getElementById("full-name");
const emailInput = document.getElementById("email");
const departmentInput = document.getElementById("department");
const yearInput = document.getElementById("year");
const phoneInput = document.getElementById("phone-number");

const formTitle = document.getElementById("form-title");
const modeBadge = document.getElementById("mode-badge");
const submitBtn = document.getElementById("submit-btn");
const cancelEditBtn = document.getElementById("cancel-edit-btn");

const searchInput = document.getElementById("search-input");
const refreshBtn = document.getElementById("refresh-btn");
const tbody = document.getElementById("students-tbody");

const statTotal = document.getElementById("stat-total");
const statDepts = document.getElementById("stat-depts");
const statShowing = document.getElementById("stat-showing");

const healthDot = document.getElementById("health-dot");
const healthText = document.getElementById("health-text");

const deleteModal = document.getElementById("delete-modal");
const modalMessage = document.getElementById("modal-message");
const modalCancelBtn = document.getElementById("modal-cancel-btn");
const modalConfirmBtn = document.getElementById("modal-confirm-btn");

let allStudents = [];
let visibleStudentsList = [];
let pendingDeleteId = null;
let searchTimer = null;

function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 3500);
}

function escapeHtml(value) {
    const div = document.createElement("div");
    div.textContent = value ?? "";
    return div.innerHTML;
}

async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();
        if (res.ok && data.status === "healthy") {
            healthDot.className = "dot ok";
            healthText.textContent = "API & DB Connected";
        } else {
            healthDot.className = "dot err";
            healthText.textContent = "Database Disconnected";
        }
    } catch {
        healthDot.className = "dot err";
        healthText.textContent = "API Unreachable";
    }
}

function updateStats(visibleStudents) {
    statShowing.textContent = String(visibleStudents.length);
    if (!searchInput.value.trim()) {
        allStudents = visibleStudents;
    }
    const baseList = allStudents.length ? allStudents : visibleStudents;
    statTotal.textContent = String(baseList.length);
    const uniqueDepts = new Set(baseList.map((s) => s.department.trim().toLowerCase()));
    statDepts.textContent = String(uniqueDepts.size);
}

function renderStudents(students) {
    visibleStudentsList = students;
    updateStats(students);

    if (!students.length) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">
                    No student records found. Use the form above to add a student.
                </td>
            </tr>`;
        return;
    }

    tbody.innerHTML = students
        .map(
            (s) => `
            <tr>
                <td><strong>${escapeHtml(s.student_id)}</strong></td>
                <td>${escapeHtml(s.full_name)}</td>
                <td>${escapeHtml(s.email)}</td>
                <td>${escapeHtml(s.department)}</td>
                <td>Year ${escapeHtml(String(s.year))}</td>
                <td>${escapeHtml(s.phone_number)}</td>
                <td class="actions-col">
                    <div class="row-actions">
                        <button type="button" class="btn btn-sm btn-edit" data-action="edit" data-id="${s.id}">Edit</button>
                        <button type="button" class="btn btn-sm btn-danger" data-action="delete" data-id="${s.id}">Delete</button>
                    </div>
                </td>
            </tr>`
        )
        .join("");
}

async function fetchStudents(query = "") {
    try {
        const url = query
            ? `${API_BASE}/students?q=${encodeURIComponent(query)}`
            : `${API_BASE}/students`;
        const res = await fetch(url);
        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.error || "Failed to load students.");
        }
        renderStudents(data.students || []);
    } catch (err) {
        showToast(err.message || "Could not connect to the backend API.", "error");
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">Error loading student records.</td>
            </tr>`;
    }
}

function resetFormMode() {
    form.reset();
    recordIdInput.value = "";
    formTitle.textContent = "Register New Student";
    modeBadge.textContent = "Create Mode";
    modeBadge.classList.remove("edit");
    submitBtn.textContent = "Add Student";
    cancelEditBtn.classList.add("hidden");
}

function startEdit(student) {
    recordIdInput.value = student.id;
    studentIdInput.value = student.student_id;
    fullNameInput.value = student.full_name;
    emailInput.value = student.email;
    departmentInput.value = student.department;
    yearInput.value = String(student.year);
    phoneInput.value = student.phone_number;

    formTitle.textContent = `Edit Student (${student.student_id})`;
    modeBadge.textContent = "Edit Mode";
    modeBadge.classList.add("edit");
    submitBtn.textContent = "Save Changes";
    cancelEditBtn.classList.remove("hidden");

    form.scrollIntoView({ behavior: "smooth", block: "start" });
}

function openDeleteModal(student) {
    pendingDeleteId = student.id;
    modalMessage.textContent = `Delete "${student.full_name}" (${student.student_id})? This action cannot be undone.`;
    deleteModal.classList.remove("hidden");
}

function closeDeleteModal() {
    pendingDeleteId = null;
    deleteModal.classList.add("hidden");
}

form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
        student_id: studentIdInput.value.trim(),
        full_name: fullNameInput.value.trim(),
        email: emailInput.value.trim(),
        department: departmentInput.value.trim(),
        year: Number(yearInput.value),
        phone_number: phoneInput.value.trim(),
    };

    const editingId = recordIdInput.value;
    const isEdit = Boolean(editingId);
    const url = isEdit ? `${API_BASE}/students/${editingId}` : `${API_BASE}/students`;
    const method = isEdit ? "PUT" : "POST";

    submitBtn.disabled = true;
    try {
        const res = await fetch(url, {
            method,
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.error || "Failed to save student.");
        }
        showToast(data.message || "Saved successfully.", "success");
        resetFormMode();
        if (searchInput.value.trim()) {
            // Refresh full total count first, then re-apply filter
            const fullRes = await fetch(`${API_BASE}/students`);
            if (fullRes.ok) {
                const fullData = await fullRes.json();
                allStudents = fullData.students || [];
            }
        }
        await fetchStudents(searchInput.value.trim());
    } catch (err) {
        showToast(err.message, "error");
    } finally {
        submitBtn.disabled = false;
    }
});

cancelEditBtn.addEventListener("click", resetFormMode);

tbody.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;

    const id = Number(btn.dataset.id);
    const student = visibleStudentsList.find((s) => s.id === id) || allStudents.find((s) => s.id === id);
    if (!student) return;

    if (btn.dataset.action === "edit") {
        startEdit(student);
    } else if (btn.dataset.action === "delete") {
        openDeleteModal(student);
    }
});

modalCancelBtn.addEventListener("click", closeDeleteModal);

deleteModal.addEventListener("click", (e) => {
    if (e.target === deleteModal) {
        closeDeleteModal();
    }
});

modalConfirmBtn.addEventListener("click", async () => {
    if (!pendingDeleteId) return;
    const idToDelete = pendingDeleteId;
    modalConfirmBtn.disabled = true;
    try {
        const res = await fetch(`${API_BASE}/students/${idToDelete}`, {
            method: "DELETE",
        });
        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.error || "Failed to delete student.");
        }
        showToast(data.message || "Student deleted.", "success");
        if (Number(recordIdInput.value) === idToDelete) {
            resetFormMode();
        }
        closeDeleteModal();
        allStudents = allStudents.filter((s) => s.id !== idToDelete);
        await fetchStudents(searchInput.value.trim());
    } catch (err) {
        showToast(err.message, "error");
    } finally {
        modalConfirmBtn.disabled = false;
    }
});

searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
        fetchStudents(searchInput.value.trim());
    }, 220);
});

refreshBtn.addEventListener("click", () => {
    checkHealth();
    fetchStudents(searchInput.value.trim());
});

document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    fetchStudents();
    setInterval(checkHealth, 15000);
});
