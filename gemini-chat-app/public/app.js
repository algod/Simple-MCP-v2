// DOM elements
const messagesContainer = document.getElementById('messages');
const messageInput = document.getElementById('messageInput');
const chatForm = document.getElementById('chatForm');
const fileInput = document.getElementById('fileInput');
const fileUploadArea = document.getElementById('fileUploadArea');
const fileDisplay = document.getElementById('fileDisplay');
const statusText = document.getElementById('statusText');
const connectionStatus = document.getElementById('connectionStatus');

// State
let selectedFile = null;
let isProcessing = false;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkServerHealth();
    setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
    // Chat form submission
    chatForm.addEventListener('submit', handleSubmit);

    // File upload
    fileUploadArea.addEventListener('click', () => {
        if (!selectedFile) {
            fileInput.click();
        }
    });

    fileInput.addEventListener('change', handleFileSelect);

    // Drag and drop
    fileUploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        fileUploadArea.classList.add('drag-over');
    });

    fileUploadArea.addEventListener('dragleave', () => {
        fileUploadArea.classList.remove('drag-over');
    });

    fileUploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        fileUploadArea.classList.remove('drag-over');
        
        const files = e.dataTransfer.files;
        if (files.length > 0 && files[0].name.endsWith('.csv')) {
            handleFile(files[0]);
        } else {
            showError('Please drop a CSV file');
        }
    });
}

// Handle form submission
async function handleSubmit(e) {
    e.preventDefault();
    
    if (isProcessing) return;
    
    const message = messageInput.value.trim();
    
    if (!message && !selectedFile) {
        showError('Please enter a message or upload a file');
        return;
    }

    isProcessing = true;
    updateStatus('Processing...');

    // Add user message to chat
    if (message || selectedFile) {
        addMessage('user', message || 'Uploaded CSV file for sorting');
    }

    // Prepare form data
    const formData = new FormData();
    if (message) {
        formData.append('message', message);
    }
    if (selectedFile) {
        formData.append('file', selectedFile);
    }

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            // Add assistant response
            addMessage('assistant', data.message);

            // If there are processed files, add download links
            if (data.allFiles && data.allFiles.length > 0) {
                // Multiple files processed
                data.allFiles.forEach((file, index) => {
                    const label = file.includes('sorted') ? 'Sorted' : 'Multiplied';
                    addDownloadLink(file, `${label} Result ${index + 1}`);
                });
            } else if (data.sortedFile) {
                // Single file (backwards compatibility)
                addDownloadLink(data.sortedFile);
            }

            // Clear input and file
            messageInput.value = '';
            clearFile();
        } else {
            showError(data.error || 'Something went wrong');
        }
    } catch (error) {
        console.error('Error:', error);
        showError('Failed to connect to server');
    } finally {
        isProcessing = false;
        updateStatus('Ready');
    }
}

// Handle file selection
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file && file.name.endsWith('.csv')) {
        handleFile(file);
    } else {
        showError('Please select a CSV file');
    }
}

// Handle file
function handleFile(file) {
    selectedFile = file;
    updateFileDisplay(file.name);
    updateStatus(`File selected: ${file.name}`);
}

// Update file display
function updateFileDisplay(filename) {
    fileDisplay.innerHTML = `
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
            <polyline points="14 2 14 8 20 8"></polyline>
            <path d="M9 15h6"></path>
        </svg>
        <span class="filename">${filename}</span>
        <button class="remove-file" onclick="clearFile()">×</button>
    `;
    fileUploadArea.classList.add('has-file');
}

// Clear file
function clearFile() {
    selectedFile = null;
    fileInput.value = '';
    fileDisplay.innerHTML = `
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
            <polyline points="14 2 14 8 20 8"></polyline>
            <line x1="16" y1="13" x2="8" y2="13"></line>
            <line x1="16" y1="17" x2="8" y2="17"></line>
            <polyline points="10 9 9 9 8 9"></polyline>
        </svg>
        <span>Click to upload CSV or drag & drop</span>
    `;
    fileUploadArea.classList.remove('has-file');
    updateStatus('Ready');
}

// Add message to chat
function addMessage(type, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = type === 'user' ? '👤' : '🤖';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Add download link
function addDownloadLink(filepath, label = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = '📄';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content download-link';
    
    // Determine label based on file or use provided label
    if (!label) {
        label = filepath.includes('sorted') ? 'Sorted CSV' : 
                filepath.includes('multiplied') ? 'Multiplied CSV' : 'Processed CSV';
    }
    
    contentDiv.innerHTML = `
        <p>Your ${label} is ready!</p>
        <a href="${filepath}" download class="download-button">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7 10 12 15 17 10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
            </svg>
            Download ${label}
        </a>
    `;
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Show error
function showError(message) {
    addMessage('assistant', `Error: ${message}`);
    updateStatus('Error', 'error');
    setTimeout(() => updateStatus('Ready'), 3000);
}

// Update status
function updateStatus(text, type = 'normal') {
    statusText.textContent = text;
    statusText.className = type === 'error' ? 'error' : '';
}

// Check server health
async function checkServerHealth() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        
        if (data.status === 'ok') {
            connectionStatus.classList.add('connected');
            if (data.mcpBridge === 'disconnected') {
                connectionStatus.classList.add('warning');
                updateStatus('MCP Bridge disconnected', 'error');
            }
        } else {
            connectionStatus.classList.remove('connected');
        }
    } catch (error) {
        connectionStatus.classList.remove('connected');
        updateStatus('Server offline', 'error');
    }
    
    // Check again in 5 seconds
    setTimeout(checkServerHealth, 5000);
}

// Make clearFile globally accessible
window.clearFile = clearFile;