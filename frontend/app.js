const API_BASE = "http://localhost:8000";

// Navigation
document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        e.preventDefault();
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.page-section').forEach(s => s.classList.remove('active'));
        
        btn.classList.add('active');
        document.getElementById(btn.dataset.target).classList.add('active');
        
        if (btn.dataset.target === 'dashboard') {
            loadDashboard();
        }
    });
});

// Load roles on start
async function loadRoles() {
    try {
        const res = await fetch(`${API_BASE}/roles`);
        const roles = await res.json();
        const select = document.getElementById('roleSelect');
        roles.forEach(role => {
            const opt = document.createElement('option');
            opt.value = role.id;
            opt.textContent = role.title;
            select.appendChild(opt);
        });
    } catch(err) {
        console.error("Failed to load roles", err);
    }
}
loadRoles();

// Fetch Dashboard Data
async function loadDashboard() {
    try {
        const res = await fetch(`${API_BASE}/candidates`);
        const candidates = await res.json();
        
        document.getElementById('stat-total').textContent = candidates.length;
        document.getElementById('stat-ats').textContent = candidates.filter(c => c.stage === 'ATS Review').length;
        document.getElementById('stat-interviews').textContent = candidates.filter(c => c.stage === 'Technical Interview').length;
        
        const tbody = document.querySelector('#candidateTable tbody');
        tbody.innerHTML = '';
        candidates.forEach(c => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${c.name || 'Unknown'}</td>
                <td>${c.email || 'N/A'}</td>
                <td>${c.stage}</td>
                <td>${c.ats_score ? c.ats_score.toFixed(1) : '-'}</td>
                <td><button class="btn-primary" style="padding: 0.5rem">View</button></td>
            `;
            tbody.appendChild(tr);
        });
    } catch(err) {
        console.error("Failed to load dashboard", err);
    }
}
loadDashboard();

// Candidate Upload
document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    btn.disabled = true;
    btn.textContent = "Processing ATS...";
    
    const formData = new FormData();
    formData.append('role_id', document.getElementById('roleSelect').value);
    formData.append('file', document.getElementById('resumeFile').files[0]);
    
    try {
        const res = await fetch(`${API_BASE}/upload_resume`, {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        
        const resultDiv = document.getElementById('atsResult');
        resultDiv.style.display = 'block';
        
        if (data.passed) {
            resultDiv.innerHTML = `<span style="color:var(--success)">Pass! Score: ${data.score}. Starting Interview...</span>`;
            setTimeout(() => startTechnicalInterview(data.candidate_id), 2000);
        } else {
            resultDiv.innerHTML = `<span style="color:var(--danger)">Rejected. Score: ${data.score}. Reasoning: ${data.reasoning}</span>`;
        }
    } catch(err) {
        console.error(err);
        alert("Upload failed.");
    } finally {
        btn.disabled = false;
        btn.textContent = "Submit to ATS";
    }
});

// Technical Interview Logic
let interviewSocket;
let timerInterval;

function startTechnicalInterview(candidateId) {
    document.querySelector('.upload-section').style.display = 'none';
    document.getElementById('interviewSection').style.display = 'block';
    
    // Prevent Copy/Paste per requirement
    const answerBox = document.getElementById('answerBox');
    answerBox.addEventListener('paste', e => e.preventDefault());
    answerBox.addEventListener('copy', e => e.preventDefault());
    
    interviewSocket = new WebSocket(`ws://localhost:8000/ws/interview/${candidateId}`);
    
    interviewSocket.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === 'question') {
            document.getElementById('questionBox').textContent = msg.content;
            startTimer();
        } else if (msg.type === 'end') {
            document.getElementById('questionBox').textContent = "Interview Completed. Thank you.";
            answerBox.style.display = 'none';
            document.getElementById('submitAnswerBtn').style.display = 'none';
            stopTimer();
        }
    };
    
    document.getElementById('submitAnswerBtn').onclick = () => {
        const val = answerBox.value;
        if (!val.trim()) return;
        interviewSocket.send(JSON.stringify({type: 'answer', content: val}));
        answerBox.value = '';
        stopTimer();
        document.getElementById('questionBox').textContent = "Evaluating... waiting for next question.";
    };
}

function startTimer() {
    const timerFill = document.getElementById('timerFill');
    const timerText = document.getElementById('timerText');
    let timeLeft = 30;
    timerFill.style.width = '100%';
    timerFill.classList.remove('timer-danger');
    
    clearInterval(timerInterval);
    timerInterval = setInterval(() => {
        timeLeft--;
        timerText.textContent = `${timeLeft}s remaining`;
        timerFill.style.width = `${(timeLeft/30)*100}%`;
        
        if (timeLeft <= 10) timerFill.classList.add('timer-danger');
        
        if (timeLeft <= 0) {
            clearInterval(timerInterval);
            interviewSocket.send(JSON.stringify({type: 'timeout'}));
            document.getElementById('answerBox').value = '';
            document.getElementById('questionBox').textContent = "Time up! Waiting for next question.";
        }
    }, 1000);
}

function stopTimer() {
    clearInterval(timerInterval);
    document.getElementById('timerFill').style.width = '100%';
    document.getElementById('timerText').textContent = 'Waiting...';
}

// HR Chatbot Logic
const chatSocket = new WebSocket(`ws://localhost:8000/ws/hr_chatbot`);
const chatBody = document.getElementById('chatBody');
const chatInput = document.getElementById('chatInput');

function appendChat(text, type) {
    const div = document.createElement('div');
    div.className = `chat-msg msg-${type}`;
    div.textContent = text;
    chatBody.appendChild(div);
    chatBody.scrollTop = chatBody.scrollHeight;
}

document.getElementById('sendChat').onclick = () => {
    const val = chatInput.value;
    if(!val.trim()) return;
    appendChat(val, 'hr');
    chatSocket.send(JSON.stringify({query: val}));
    chatInput.value = '';
};

chatInput.addEventListener('keypress', (e) => {
    if(e.key === 'Enter') document.getElementById('sendChat').click();
});

chatSocket.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    appendChat(msg.content, 'ai');
};
