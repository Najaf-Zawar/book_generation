// Config
const API_URL = "http://127.0.0.1:8000";

let currentBookId = null;
let pollInterval = null;

// Global state to access full book object
window.currentBookState = null;

// Track which chapters are expanded (so polling doesn't close them)
let expandedChapters = new Set();

// Navigation
function showSection(id) {
    document.querySelectorAll('.view-section').forEach(el => el.classList.add('hidden'));
    document.getElementById(id).classList.remove('hidden');
    document.querySelector('.nav-btn').classList.remove('active');
}

// API Calls
async function createBook() {
    const title = document.getElementById('input-title').value;
    const notes = document.getElementById('input-notes').value;
    const statusEl = document.getElementById('create-status');

    if (!title) return alert("Title is required");

    statusEl.innerText = "Creating project...";

    try {
        const res = await fetch(`${API_URL}/books`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, notes })
        });
        const data = await res.json();

        statusEl.innerText = "Project created!";
        loadProject(data.id);

    } catch (e) {
        statusEl.innerText = "Error: " + e.message;
    }
}

async function loadProject(id) {
    currentBookId = id;
    showSection('active-project');

    // Start Polling
    if (pollInterval) clearInterval(pollInterval);
    fetchBookData(); // Initial
    pollInterval = setInterval(fetchBookData, 3000); // 3s Poll
}

async function fetchBookData() {
    if (!currentBookId) return;

    // CRITICAL: Don't re-render if user is actively typing in a textarea
    const activeElement = document.activeElement;
    if (activeElement && activeElement.tagName === 'TEXTAREA') {
        console.log('Skipping render - user is typing');
        return; // Skip this poll cycle
    }

    try {
        const res = await fetch(`${API_URL}/books/${currentBookId}`);
        const book = await res.json();

        // Store globally
        window.currentBookState = book;

        // Update Header
        document.getElementById('current-book-title').innerText = book.title;
        document.getElementById('current-book-status').innerText = book.status.toUpperCase();

        // Update Outline UI
        renderOutline(book.outline);

        // Update Chapters UI
        renderChapters(book.chapters);

        // Show/Hide stages based on workflow progress
        const chaptersCard = document.querySelector('.chapters-card');
        const exportCard = document.querySelector('.export-card');

        // Only show Stage 2 if outline is approved (chapters will exist in DB)
        if (book.chapters && book.chapters.length > 0) {
            chaptersCard.style.display = 'block';
        } else {
            chaptersCard.style.display = 'none';
        }

        // Only show Stage 3 if at least one chapter is generated
        const hasGeneratedChapters = book.chapters && book.chapters.some(ch => ch.status === 'generated');
        if (hasGeneratedChapters) {
            exportCard.style.display = 'block';
        } else {
            exportCard.style.display = 'none';
        }

    } catch (e) {
        console.error("Poll Error", e);
    }
}

function renderOutline(outline) {
    const contentBox = document.getElementById('outline-content');
    const actionsBox = document.getElementById('outline-actions');
    const stateText = document.getElementById('outline-state');
    const feedbackBox = document.getElementById('outline-feedback');

    if (!outline) {
        stateText.innerText = "Pending Generation...";
        contentBox.classList.add('hidden');
        actionsBox.classList.add('hidden');
        return;
    }

    stateText.innerText = outline.status.toUpperCase();

    // Check if parsed content is JSON or string
    let displayContent = "";
    if (outline.parsed_content && outline.parsed_content.chapters) {
        // Pretty JSON
        displayContent = JSON.stringify(outline.parsed_content, null, 2);
    } else {
        displayContent = outline.content;
    }

    contentBox.innerText = displayContent;
    contentBox.classList.remove('hidden');

    if (outline.status === 'review_needed') {
        actionsBox.classList.remove('hidden');
        feedbackBox.classList.remove('hidden');
    } else {
        actionsBox.classList.add('hidden');
        feedbackBox.classList.add('hidden');
    }
}

async function reviewOutline(approved) {
    const notes = document.getElementById('outline-feedback').value;

    // Show loading overlay on outline content
    const outlineContent = document.getElementById('outline-content');
    outlineContent.innerHTML = '<div style="text-align:center; padding:40px; color:#888;">⏳ Processing outline...</div>';
    outlineContent.classList.remove('hidden');

    // Hide action buttons
    document.getElementById('outline-actions').classList.add('hidden');
    document.getElementById('outline-feedback').classList.add('hidden');

    await fetch(`${API_URL}/books/${currentBookId}/outline/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved, notes })
    });

    // Clear the feedback field
    document.getElementById('outline-feedback').value = '';
}

function renderChapters(chapters) {
    const list = document.getElementById('chapter-list');

    // PRESERVE SCROLL POSITIONS before re-rendering
    const listScrollTop = list.scrollTop || 0;
    const chapterScrollPositions = {};

    // Save scroll position of each expanded chapter content
    expandedChapters.forEach(num => {
        const contentEl = document.getElementById(`content-${num}`);
        if (contentEl) {
            // Check for rendered markdown content first, then fall back to code-block
            const scrollableContent = contentEl.querySelector('.chapter-content-rendered') || contentEl.querySelector('.code-block');
            if (scrollableContent) {
                chapterScrollPositions[num] = scrollableContent.scrollTop || 0;
            }
        }
    });

    // PRESERVE FOCUS STATE before re-rendering
    const activeElement = document.activeElement;
    let focusedTextareaId = null;
    let cursorPosition = null;

    if (activeElement && activeElement.tagName === 'TEXTAREA' && activeElement.id.startsWith('notes-')) {
        focusedTextareaId = activeElement.id;
        cursorPosition = activeElement.selectionStart;
    }

    list.innerHTML = "";

    // Get descriptions from outline
    const outline = window.currentBookState.outline;
    let outlineChapters = [];
    if (outline && outline.parsed_content && outline.parsed_content.chapters) {
        outlineChapters = outline.parsed_content.chapters;
    }

    // Count pending chapters
    const pendingCount = chapters.filter(ch => ch.status === 'planned').length;
    const nextPlanned = chapters.find(ch => ch.status === 'planned');

    // Check if any chapter is currently being generated
    const isGenerating = chapters.some(ch =>
        ch.status === 'researching' ||
        ch.status === 'writing' ||
        ch.status === 'summarizing'
    );

    // Update top buttons dynamically
    const generateBtn = document.querySelector('.chapter-controls .btn-primary');
    const generateAllBtn = document.querySelector('.chapter-controls .btn-secondary');

    if (generateBtn && generateAllBtn) {
        if (isGenerating) {
            // A chapter is currently being generated - show loading state
            generateBtn.innerText = '⏳ Generating chapter...';
            generateBtn.disabled = true;
            generateBtn.style.opacity = '0.6';
            generateAllBtn.style.display = 'none';
        } else if (pendingCount === 0) {
            generateBtn.innerText = '✓ All Chapters Generated';
            generateBtn.disabled = true;
            generateBtn.style.opacity = '0.5';
            generateAllBtn.style.display = 'none';
        } else if (nextPlanned) {
            generateBtn.innerText = `Generate: "${nextPlanned.title}"`;
            generateBtn.disabled = false;
            generateBtn.style.opacity = '1';
            if (pendingCount > 1) {
                generateAllBtn.innerText = `Auto-Generate All ${pendingCount} Chapters`;
                generateAllBtn.style.display = 'inline-block';
            } else {
                generateAllBtn.style.display = 'none';
            }
        }
    }

    chapters.forEach(ch => {
        const item = document.createElement('div');
        item.className = 'chapter-item';
        item.style.display = 'block';

        let statusHtml = `<span class="status-badge ${ch.status === 'generated' ? 'status-generated' : ''}">${ch.status}</span>`;

        // Find description
        const outCh = outlineChapters.find(o => o.number === ch.chapter_number);
        const description = outCh ? outCh.summary : "No description.";

        // Header
        const header = document.createElement('div');
        header.className = 'chapter-header';
        header.style.padding = '10px';
        header.style.cursor = 'pointer';
        header.onclick = () => toggleChapter(ch.chapter_number);
        header.innerHTML = `
            <span><span class="rotate-icon" id="icon-${ch.chapter_number}">▶</span> <strong>Ch ${ch.chapter_number}:</strong> ${ch.title}</span>
            <div>${statusHtml}</div>
        `;

        // Content Area
        const contentArea = document.createElement('div');
        contentArea.id = `content-${ch.chapter_number}`;
        contentArea.className = 'chapter-content-box hidden';
        contentArea.style.background = '#15171b';
        contentArea.style.padding = '15px';
        contentArea.style.borderTop = '1px solid #2d3039';
        contentArea.style.marginTop = '10px';
        contentArea.style.borderRadius = '0 0 6px 6px';

        // CRITICAL: Stop event propagation so clicking inside doesn't close the accordion
        contentArea.onclick = (e) => e.stopPropagation();


        if (ch.status === 'generated') {
            // Render markdown content as HTML
            const renderedContent = marked.parse(ch.content);

            contentArea.innerHTML = `
                <div style="font-style:italic; color:#888; margin-bottom:10px;">📋 Goal: ${description}</div>
                <div class="chapter-content-rendered" style="max-height: 500px; overflow:auto; padding:15px; background:#0a0b0d; border-radius:6px;">${renderedContent}</div>
                <div style="margin-top:10px; border-top:1px solid #333; padding-top:10px;">
                    <h4>🔄 Regenerate This Chapter</h4>
                    <p style="font-size:0.8rem; color:#aaa;">Provide feedback to improve the AI's next attempt:</p>
                    <textarea id="notes-${ch.chapter_number}" placeholder="e.g. Add more examples, expand section 2..." style="width:100%; height:60px; margin-bottom:5px; background:#111; border:1px solid #333; color:white; padding:8px; border-radius:4px;"></textarea>
                    <button class="btn-danger" style="width:100%; font-size:0.9rem" onclick="regenerateChapter(${ch.chapter_number})">🔄 Regenerate with These Notes</button>
                </div>
            `;
        } else if (ch.status === 'researching' || ch.status === 'writing' || ch.status === 'summarizing') {
            // Show loading state for chapters being generated
            contentArea.innerHTML = `
                <div style="text-align:center; padding:60px 20px; color:#888;">
                    <div style="font-size:2rem; margin-bottom:15px;">⏳</div>
                    <div style="font-size:1.1rem; color:#9ca3af; font-weight:500;">Generating chapter...</div>
                    <div style="font-size:0.85rem; color:#6b7280; margin-top:8px;">Status: ${ch.status}</div>
                </div>
            `;
        } else {
            // Planned chapter - show saved instructions if they exist
            let savedInstructionsHtml = '';
            if (ch.notes && ch.notes.trim()) {
                savedInstructionsHtml = `
                    <div class="saved-instructions-display" style="background:#1a1d24; border-left:3px solid #6366f1; padding:10px; margin:10px 0; border-radius:4px;">
                        <div style="font-size:0.75rem; color:#9ca3af; text-transform:uppercase; margin-bottom:5px;">📝 Saved Instructions:</div>
                        <div style="color:#e0e0e0; font-size:0.9rem; white-space:pre-wrap;">${ch.notes}</div>
                    </div>
                `;
            }

            contentArea.innerHTML = `
                <div style="font-style:italic; color:#888; margin-bottom:10px;">📋 Goal: ${description}</div>
                ${savedInstructionsHtml}
                <div style="background:#222; padding:10px; border-radius:4px;">
                    <h4>📝 Pre-Generation Instructions</h4>
                    <p style="font-size:0.8rem; color:#aaa;">Add specific instructions to guide the AI:</p>
                    <textarea id="notes-${ch.chapter_number}" placeholder="e.g. Include case studies, focus on practical examples..." style="width:100%; height:80px; margin-bottom:5px; background:#111; border:1px solid #333; color:white; padding:8px; border-radius:4px;"></textarea>
                    <button class="btn-primary" style="width:100%; font-size:0.9rem" onclick="saveNotes(${ch.chapter_number})">💾 Save Instructions</button>
                </div>
            `;
        }

        item.appendChild(header);
        item.appendChild(contentArea);
        list.appendChild(item);
    });

    // Restore expanded state after re-render
    expandedChapters.forEach(num => {
        const el = document.getElementById(`content-${num}`);
        const icon = document.getElementById(`icon-${num}`);
        if (el && icon) {
            el.classList.remove('hidden');
            icon.style.transform = 'rotate(90deg)';
        }
    });

    // RESTORE FOCUS to textarea if it was focused before re-render
    if (focusedTextareaId) {
        const textarea = document.getElementById(focusedTextareaId);
        if (textarea) {
            textarea.focus();
            if (cursorPosition !== null) {
                textarea.setSelectionRange(cursorPosition, cursorPosition);
            }
        }
    }

    // RESTORE SCROLL POSITIONS
    list.scrollTop = listScrollTop;

    // Restore scroll position of chapter content areas
    Object.keys(chapterScrollPositions).forEach(num => {
        const contentEl = document.getElementById(`content-${num}`);
        if (contentEl) {
            // Check for rendered markdown content first, then fall back to code-block
            const scrollableContent = contentEl.querySelector('.chapter-content-rendered') || contentEl.querySelector('.code-block');
            if (scrollableContent) {
                scrollableContent.scrollTop = chapterScrollPositions[num];
            }
        }
    });
}

function toggleChapter(num) {
    const el = document.getElementById(`content-${num}`);
    const icon = document.getElementById(`icon-${num}`);
    if (el.classList.contains('hidden')) {
        el.classList.remove('hidden');
        icon.style.transform = 'rotate(90deg)';
        expandedChapters.add(num); // Remember this is open
    } else {
        el.classList.add('hidden');
        icon.style.transform = 'rotate(0deg)';
        expandedChapters.delete(num); // Remember this is closed
    }
}

async function saveNotes(num) {
    const textarea = document.getElementById(`notes-${num}`);
    const notes = textarea.value;

    await fetch(`${API_URL}/books/${currentBookId}/chapters/${num}/notes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ notes })
    });

    // Clear the field after saving
    textarea.value = '';

    // Display saved instructions below the goal
    const contentArea = document.getElementById(`content-${num}`);
    if (contentArea) {
        // Remove any existing saved instructions display
        const existingInstructions = contentArea.querySelector('.saved-instructions-display');
        if (existingInstructions) {
            existingInstructions.remove();
        }

        // Add new saved instructions display if there are notes
        if (notes.trim()) {
            const goalSection = contentArea.querySelector('[style*="font-style:italic"]');
            const instructionsDisplay = document.createElement('div');
            instructionsDisplay.className = 'saved-instructions-display';
            instructionsDisplay.style.cssText = 'background:#1a1d24; border-left:3px solid #6366f1; padding:10px; margin:10px 0; border-radius:4px;';
            instructionsDisplay.innerHTML = `
                <div style="font-size:0.75rem; color:#9ca3af; text-transform:uppercase; margin-bottom:5px;">📝 Saved Instructions:</div>
                <div style="color:#e0e0e0; font-size:0.9rem; white-space:pre-wrap;">${notes}</div>
            `;

            if (goalSection && goalSection.parentNode) {
                goalSection.parentNode.insertBefore(instructionsDisplay, goalSection.nextSibling);
            }
        }

        // Show brief success message
        const successMsg = document.createElement('div');
        successMsg.style.cssText = 'background:#10b981; color:white; padding:8px; border-radius:4px; margin-top:5px; text-align:center; font-size:0.85rem;';
        successMsg.innerText = '✓ Instructions saved!';
        contentArea.appendChild(successMsg);
        setTimeout(() => successMsg.remove(), 2000);
    }
}

async function regenerateChapter(num) {
    const textarea = document.getElementById(`notes-${num}`);
    const notes = textarea.value;
    if (!confirm("This will overwrite the existing chapter. Continue?")) return;

    // Show loading overlay on the ENTIRE chapter content area
    const contentArea = document.getElementById(`content-${num}`);
    if (contentArea) {
        contentArea.innerHTML = `
            <div style="text-align:center; padding:60px 20px; color:#888;">
                <div style="font-size:2rem; margin-bottom:15px;">⏳</div>
                <div style="font-size:1.1rem; color:#9ca3af; font-weight:500;">Regenerating chapter...</div>
                <div style="font-size:0.85rem; color:#6b7280; margin-top:8px;">Please wait...</div>
            </div>
        `;
    }

    await fetch(`${API_URL}/books/${currentBookId}/chapters/${num}/regenerate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ notes })
    });
}

async function generateNextChapter() {
    // Find which chapter is being generated
    const book = window.currentBookState;
    if (!book || !book.chapters) return;

    const nextPlanned = book.chapters.find(ch => ch.status === 'planned');
    if (!nextPlanned) return;

    // Show inline message that generation started
    const btn = document.querySelector('.chapter-controls .btn-primary');
    if (btn) {
        const originalText = btn.innerText;
        btn.innerText = '⏳ Starting generation...';
        btn.disabled = true;

        await fetch(`${API_URL}/books/${currentBookId}/chapters/generate`, { method: 'POST' });

        // Reset button after a moment
        setTimeout(() => {
            btn.innerText = originalText;
            btn.disabled = false;
        }, 2000);
    } else {
        await fetch(`${API_URL}/books/${currentBookId}/chapters/generate`, { method: 'POST' });
    }
}

async function generateAllChapters() {
    if (!confirm("Generate all remaining chapters automatically?")) return;
    await fetch(`${API_URL}/books/${currentBookId}/chapters/generate-all`, { method: 'POST' });
}

// async function exportBook() {
//     const res = await fetch(`${API_URL}/books/${currentBookId}/compile`);
//     const data = await res.json();
//     const preview = document.getElementById('export-preview');
//     preview.innerText = data.content;
//     preview.classList.remove('hidden');

//     // Trigger download
//     const blob = new Blob([data.content], { type: 'text/markdown' });
//     const url = window.URL.createObjectURL(blob);
//     const a = document.createElement('a');
//     a.href = url;
//     a.download = `book_${currentBookId}.md`;
//     a.click();
// }
async function exportBook() {
    const res = await fetch(`${API_URL}/books/${currentBookId}/compile`);
    const data = await res.json();

    // Trigger download
    const blob = new Blob([data.content], { type: 'text/markdown' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `book_${currentBookId}.md`;
    a.click();
}

async function viewBook() {
    const res = await fetch(`${API_URL}/books/${currentBookId}/compile`);
    const data = await res.json();

    const previewContainer = document.getElementById('book-preview');
    const previewContent = document.getElementById('book-preview-content');

    // Convert markdown to HTML
    const htmlContent = marked.parse(data.content);

    previewContent.innerHTML = htmlContent;
    previewContainer.classList.remove('hidden');

    // Scroll to preview
    previewContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function closeBookPreview() {
    const previewContainer = document.getElementById('book-preview');
    previewContainer.classList.add('hidden');
}
