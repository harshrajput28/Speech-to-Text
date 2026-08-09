/**
 * Speech-to-Text Studio - Client Application JavaScript
 */

document.addEventListener('DOMContentLoaded', () => {

    // --- State Variables ---
    let activeTab = 'micTab';
    let mediaRecorder = null;
    let audioChunks = [];
    let audioContext = null;
    let analyserNode = null;
    let animFrameId = null;
    let recordStartTime = 0;
    let recordElapsedTime = 0;
    let recordTimerInterval = null;
    let currentRecordBlob = null;
    let selectedUploadFile = null;
    let currentRecordId = null;
    let currentSegments = [];

    // --- DOM Elements ---
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    // Mic Elements
    const btnRecord = document.getElementById('btnRecord');
    const btnPause = document.getElementById('btnPause');
    const btnStop = document.getElementById('btnStop');
    const btnTranscribeMic = document.getElementById('btnTranscribeMic');
    const recordingTimer = document.getElementById('recordingTimer');
    const waveformCanvas = document.getElementById('waveformCanvas');
    const micLanguage = document.getElementById('micLanguage');
    const micTask = document.getElementById('micTask');
    const micTag = document.getElementById('micTag');
    const micTitle = document.getElementById('micTitle');
    
    // Upload Elements
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const fileSize = document.getElementById('fileSize');
    const btnRemoveFile = document.getElementById('btnRemoveFile');
    const uploadLanguage = document.getElementById('uploadLanguage');
    const uploadTask = document.getElementById('uploadTask');
    const uploadTag = document.getElementById('uploadTag');
    const uploadTitle = document.getElementById('uploadTitle');
    const btnTranscribeUpload = document.getElementById('btnTranscribeUpload');
    const progressContainer = document.getElementById('progressContainer');
    const progressFill = document.getElementById('progressFill');
    const progressPercent = document.getElementById('progressPercent');
    const progressStatus = document.getElementById('progressStatus');

    // Player & Segments
    const mainAudioPlayer = document.getElementById('mainAudioPlayer');
    const segmentsContainer = document.getElementById('segmentsContainer');

    // Editor & Stats
    const transcriptTextarea = document.getElementById('transcriptTextarea');
    const statLanguage = document.getElementById('statLanguage');
    const statWords = document.getElementById('statWords');
    const statChars = document.getElementById('statChars');
    const statDuration = document.getElementById('statDuration');
    const btnCopy = document.getElementById('btnCopy');
    const btnClear = document.getElementById('btnClear');
    const btnSave = document.getElementById('btnSave');
    const btnExportMenu = document.getElementById('btnExportMenu');
    const exportMenu = document.getElementById('exportMenu');

    // History
    const historySearch = document.getElementById('historySearch');
    const historyTagFilter = document.getElementById('historyTagFilter');
    const historyGrid = document.getElementById('historyGrid');

    // Toast
    const toast = document.getElementById('toastNotification');
    const toastMessage = document.getElementById('toastMessage');

    // ==========================================
    // 1. TAB SWITCHING
    // ==========================================
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            const target = btn.dataset.tab;
            document.getElementById(target).classList.add('active');
            activeTab = target;
        });
    });

    // ==========================================
    // 2. LIVE MICROPHONE RECORDING & CANVAS VISUALIZER
    // ==========================================
    const canvasCtx = waveformCanvas.getContext('2d');

    function drawWaveform() {
        if (!analyserNode) return;
        const bufferLength = analyserNode.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);
        analyserNode.getByteFrequencyData(dataArray);

        canvasCtx.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);
        
        const barWidth = (waveformCanvas.width / bufferLength) * 2.5;
        let x = 0;

        for (let i = 0; i < bufferLength; i++) {
            const barHeight = (dataArray[i] / 255) * waveformCanvas.height;

            const gradient = canvasCtx.createLinearGradient(0, waveformCanvas.height, 0, 0);
            gradient.addColorStop(0, '#7c3aed');
            gradient.addColorStop(1, '#06b6d4');

            canvasCtx.fillStyle = gradient;
            canvasCtx.fillRect(x, waveformCanvas.height - barHeight, barWidth, barHeight);

            x += barWidth + 2;
        }

        animFrameId = requestAnimationFrame(drawWaveform);
    }

    function updateTimerDisplay() {
        const totalMs = recordElapsedTime + (Date.now() - recordStartTime);
        const totalSecs = Math.floor(totalMs / 1000);
        const mins = Math.floor(totalSecs / 60);
        const secs = totalSecs % 60;
        const ms = Math.floor((totalMs % 1000) / 100);
        recordingTimer.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}.${ms}`;
    }

    btnRecord.addEventListener('click', async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            // Audio Context setup
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const source = audioContext.createMediaStreamSource(stream);
            analyserNode = audioContext.createAnalyser();
            analyserNode.fftSize = 64;
            source.connect(analyserNode);
            drawWaveform();

            // MediaRecorder setup
            audioChunks = [];
            mediaRecorder = new MediaRecorder(stream);
            mediaRecorder.ondataavailable = e => audioChunks.push(e.data);

            mediaRecorder.onstop = () => {
                currentRecordBlob = new Blob(audioChunks, { type: 'audio/wav' });
                btnTranscribeMic.disabled = false;
                showToast('Recording stopped. Ready to transcribe!');
                if (stream) stream.getTracks().forEach(t => t.stop());
                if (animFrameId) cancelAnimationFrame(animFrameId);
                canvasCtx.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);
            };

            mediaRecorder.start(100);
            recordStartTime = Date.now();
            recordElapsedTime = 0;
            recordTimerInterval = setInterval(updateTimerDisplay, 100);

            btnRecord.disabled = true;
            btnPause.disabled = false;
            btnStop.disabled = false;
            btnTranscribeMic.disabled = true;
            btnRecord.classList.add('btn-record');

        } catch (err) {
            console.error(err);
            showToast('Microphone access denied or unavailable: ' + err.message);
        }
    });

    btnPause.addEventListener('click', () => {
        if (!mediaRecorder) return;

        if (mediaRecorder.state === 'recording') {
            mediaRecorder.pause();
            clearInterval(recordTimerInterval);
            recordElapsedTime += Date.now() - recordStartTime;
            btnPause.querySelector('span').textContent = 'Resume';
            btnRecord.classList.remove('btn-record');
        } else if (mediaRecorder.state === 'paused') {
            mediaRecorder.resume();
            recordStartTime = Date.now();
            recordTimerInterval = setInterval(updateTimerDisplay, 100);
            btnPause.querySelector('span').textContent = 'Pause';
            btnRecord.classList.add('btn-record');
        }
    });

    btnStop.addEventListener('click', () => {
        if (!mediaRecorder) return;
        mediaRecorder.stop();
        clearInterval(recordTimerInterval);
        btnRecord.disabled = false;
        btnPause.disabled = true;
        btnStop.disabled = true;
        btnPause.querySelector('span').textContent = 'Pause';
        btnRecord.classList.remove('btn-record');
    });

    btnTranscribeMic.addEventListener('click', () => {
        if (!currentRecordBlob) return;
        const formData = new FormData();
        formData.append('audio', currentRecordBlob, 'mic_recording.wav');
        formData.append('language', micLanguage ? micLanguage.value : 'auto');
        formData.append('task', micTask ? micTask.value : 'transcribe');
        formData.append('tag', micTag.value);
        formData.append('title', micTitle.value);

        sendTranscriptionRequest(formData);
    });

    // ==========================================
    // 3. FILE UPLOAD & DROPZONE
    // ==========================================
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, e => {
            e.preventDefault();
            e.stopPropagation();
        });
    });

    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, () => dropzone.classList.add('dragover'));
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, () => dropzone.classList.remove('dragover'));
    });

    dropzone.addEventListener('drop', e => {
        const files = e.dataTransfer.files;
        if (files.length) handleSelectedFile(files[0]);
    });

    fileInput.addEventListener('change', e => {
        if (fileInput.files.length) handleSelectedFile(fileInput.files[0]);
    });

    function handleSelectedFile(file) {
        const validExts = ['wav', 'mp3', 'm4a', 'flac', 'ogg', 'webm'];
        const ext = file.name.split('.').pop().toLowerCase();

        if (!validExts.includes(ext)) {
            showToast('Unsupported audio file format. Please upload .wav, .mp3, .m4a, or .flac');
            return;
        }

        selectedUploadFile = file;
        fileName.textContent = file.name;
        fileSize.textContent = (file.size / (1024 * 1024)).toFixed(2) + ' MB';
        
        dropzone.querySelector('.dropzone-content').classList.add('hidden');
        fileInfo.classList.remove('hidden');
        btnTranscribeUpload.disabled = false;
    }

    btnRemoveFile.addEventListener('click', (e) => {
        e.stopPropagation();
        selectedUploadFile = null;
        fileInput.value = '';
        dropzone.querySelector('.dropzone-content').classList.remove('hidden');
        fileInfo.classList.add('hidden');
        btnTranscribeUpload.disabled = true;
    });

    btnTranscribeUpload.addEventListener('click', () => {
        if (!selectedUploadFile) return;

        const formData = new FormData();
        formData.append('audio', selectedUploadFile);
        formData.append('language', uploadLanguage ? uploadLanguage.value : 'auto');
        formData.append('task', uploadTask ? uploadTask.value : 'transcribe');
        formData.append('tag', uploadTag.value);
        formData.append('title', uploadTitle.value);

        sendTranscriptionRequest(formData, true);
    });

    // ==========================================
    // 4. TRANSCRIPTION REQUEST & PROGRESS HANDLER
    // ==========================================
    function sendTranscriptionRequest(formData, showProgress = false) {
        if (showProgress) {
            progressContainer.classList.remove('hidden');
            progressFill.style.width = '0%';
            progressPercent.textContent = '0%';
            progressStatus.textContent = 'Uploading audio file...';
        }

        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/api/transcribe', true);

        if (showProgress) {
            xhr.upload.onprogress = e => {
                if (e.lengthComputable) {
                    const percent = Math.round((e.loaded / e.total) * 100);
                    progressFill.style.width = percent + '%';
                    progressPercent.textContent = percent + '%';
                    if (percent === 100) {
                        progressStatus.textContent = 'Transcribing audio with Whisper AI...';
                    }
                }
            };
        }

        xhr.onload = () => {
            if (showProgress) progressContainer.classList.add('hidden');

            if (xhr.status === 200) {
                const res = JSON.parse(xhr.responseText);
                if (res.success) {
                    showToast('Transcription ready!');
                    loadTranscriptionIntoUI(res.data);
                    loadHistory();
                } else {
                    showToast('Error: ' + res.error);
                }
            } else {
                showToast('Server error during transcription.');
            }
        };

        xhr.onerror = () => {
            if (showProgress) progressContainer.classList.add('hidden');
            showToast('Network error occurred.');
        };

        xhr.send(formData);
    }

    // ==========================================
    // 5. POPULATE UI & TIMESTAMPED INTERACTIVE SEGMENTS
    // ==========================================
    function loadTranscriptionIntoUI(data) {
        currentRecordId = data.id;
        currentSegments = data.segments || [];

        // Main Audio Player Setup
        mainAudioPlayer.src = data.audio_path;
        mainAudioPlayer.load();

        // Render Segments
        renderSegments(currentSegments);

        // Editor & Stats
        transcriptTextarea.value = data.transcript_text;
        if (statLanguage) statLanguage.textContent = data.language_name || data.language || 'Auto';
        updateEditorStats(data.transcript_text, data.duration);
        btnSave.disabled = false;
    }

    function renderSegments(segments) {
        segmentsContainer.innerHTML = '';

        if (!segments || segments.length === 0) {
            segmentsContainer.innerHTML = `
                <div class="empty-state">
                    <p>No timestamp segments found.</p>
                </div>`;
            return;
        }

        segments.forEach(seg => {
            const card = document.createElement('div');
            card.className = 'segment-card';
            card.dataset.start = seg.start;
            card.dataset.end = seg.end;

            const startMin = String(Math.floor(seg.start / 60)).padStart(2, '0');
            const startSec = String(Math.floor(seg.start % 60)).padStart(2, '0');
            const endMin = String(Math.floor(seg.end / 60)).padStart(2, '0');
            const endSec = String(Math.floor(seg.end % 60)).padStart(2, '0');

            card.innerHTML = `
                <div class="segment-header">
                    <span class="timestamp-badge">⏱️ [${startMin}:${startSec} - ${endMin}:${endSec}]</span>
                </div>
                <div class="segment-text">${escapeHtml(seg.text)}</div>
            `;

            // Interactive Play-on-Click timestamp seek!
            card.addEventListener('click', () => {
                mainAudioPlayer.currentTime = parseFloat(seg.start);
                mainAudioPlayer.play();
                highlightSegment(card);
            });

            segmentsContainer.appendChild(card);
        });
    }

    // Synchronize Audio Player playback time with Segment cards
    mainAudioPlayer.addEventListener('timeupdate', () => {
        const currentTime = mainAudioPlayer.currentTime;
        const segmentCards = document.querySelectorAll('.segment-card');

        segmentCards.forEach(card => {
            const start = parseFloat(card.dataset.start);
            const end = parseFloat(card.dataset.end);

            if (currentTime >= start && currentTime <= end) {
                highlightSegment(card);
            } else {
                card.classList.remove('playing');
            }
        });
    });

    function highlightSegment(activeCard) {
        document.querySelectorAll('.segment-card').forEach(c => c.classList.remove('playing'));
        activeCard.classList.add('playing');
        activeCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // ==========================================
    // 6. EDITOR STATS & QUICK ACTIONS
    // ==========================================
    transcriptTextarea.addEventListener('input', () => {
        const text = transcriptTextarea.value;
        const words = text.trim() ? text.trim().split(/\s+/).length : 0;
        const chars = text.length;
        statWords.textContent = words;
        statChars.textContent = chars;
        btnSave.disabled = false;
    });

    function updateEditorStats(text, duration = 0) {
        const words = text.trim() ? text.trim().split(/\s+/).length : 0;
        const chars = text.length;
        statWords.textContent = words;
        statChars.textContent = chars;
        statDuration.textContent = duration ? `${duration}s` : '0s';
    }

    btnCopy.addEventListener('click', () => {
        const text = transcriptTextarea.value;
        if (!text) return;
        navigator.clipboard.writeText(text).then(() => {
            showToast('Copied transcript to clipboard!');
        });
    });

    btnClear.addEventListener('click', () => {
        transcriptTextarea.value = '';
        updateEditorStats('');
        btnSave.disabled = false;
        showToast('Transcript cleared');
    });

    btnSave.addEventListener('click', () => {
        if (!currentRecordId) {
            showToast('No record loaded to save.');
            return;
        }

        fetch(`/api/history/${currentRecordId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ transcript_text: transcriptTextarea.value })
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showToast('Transcript saved successfully!');
                loadHistory();
            }
        });
    });

    // Export Menu Handling
    btnExportMenu.addEventListener('click', (e) => {
        e.stopPropagation();
        exportMenu.classList.toggle('hidden');
    });

    document.addEventListener('click', () => exportMenu.classList.add('hidden'));

    document.querySelectorAll('.export-option').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const format = e.target.dataset.format;
            if (!currentRecordId) {
                showToast('Please select or transcribe an audio file first.');
                return;
            }
            window.location.href = `/api/export/${currentRecordId}/${format}`;
            showToast(`Exporting ${format.toUpperCase()} document...`);
        });
    });

    // ==========================================
    // 7. HISTORY DRAWER & FILTERING
    // ==========================================
    function loadHistory() {
        const tag = historyTagFilter.value;
        const search = historySearch.value.trim();

        let url = `/api/history?tag=${encodeURIComponent(tag)}`;
        if (search) url += `&search=${encodeURIComponent(search)}`;

        fetch(url)
            .then(res => {
                if (res.status === 401) {
                    window.location.href = '/login';
                    return;
                }
                return res.json();
            })
            .then(res => {
                if (res && res.success) {
                    renderHistoryGrid(res.data);
                }
            });
    }

    historySearch.addEventListener('input', debounce(loadHistory, 300));
    historyTagFilter.addEventListener('change', loadHistory);

    function renderHistoryGrid(records) {
        historyGrid.innerHTML = '';
        if (!records || records.length === 0) {
            historyGrid.innerHTML = `<div class="empty-state" style="grid-column: 1/-1;"><p>No history records found.</p></div>`;
            return;
        }

        records.forEach(rec => {
            const card = document.createElement('div');
            card.className = 'history-card';
            card.innerHTML = `
                <div class="history-card-header">
                    <span class="history-title" title="${escapeHtml(rec.title)}">${escapeHtml(rec.title)}</span>
                    <span class="tag-pill">${escapeHtml(rec.tag)}</span>
                </div>
                <p class="history-preview">${escapeHtml(rec.transcript_text)}</p>
                <div class="history-meta">
                    <span>📅 ${rec.created_at}</span>
                    <span>⏱️ ${rec.duration}s</span>
                </div>
                <div class="history-actions" style="margin-top: 6px;">
                    <button class="btn btn-secondary btn-sm btn-load" data-id="${rec.id}">Open</button>
                    <button class="btn btn-secondary btn-sm btn-del" data-id="${rec.id}" style="color: var(--danger);">Delete</button>
                </div>
            `;

            card.querySelector('.btn-load').addEventListener('click', () => {
                fetch(`/api/history/${rec.id}`)
                    .then(r => r.json())
                    .then(res => {
                        if (res.success) {
                            loadTranscriptionIntoUI(res.data);
                            showToast('Loaded transcript from history.');
                        }
                    });
            });

            card.querySelector('.btn-del').addEventListener('click', () => {
                if (confirm('Are you sure you want to delete this recording history?')) {
                    fetch(`/api/history/${rec.id}`, { method: 'DELETE' })
                        .then(r => r.json())
                        .then(res => {
                            if (res.success) {
                                showToast('Record deleted.');
                                loadHistory();
                            }
                        });
                }
            });

            historyGrid.appendChild(card);
        });
    }

    // Helper Toast
    function showToast(msg) {
        toastMessage.textContent = msg;
        toast.classList.remove('hidden');
        setTimeout(() => toast.classList.add('hidden'), 3500);
    }

    function escapeHtml(str) {
        if (!str) return '';
        return str.replace(/[&<>"']/g, match => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }[match]));
    }

    function debounce(func, wait) {
        let timeout;
        return function(...args) {
            clearTimeout(timeout);
            timeout = setTimeout(() => func.apply(this, args), wait);
        };
    }

    // Initial load
    loadHistory();
});
