// MAGNUS Frontend JavaScript Engine
document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const statusBadge = document.getElementById("system-status-badge");
    const statusCaption = document.getElementById("status-caption");
    const orbCore = document.querySelector(".orb-core");
    const transcriptFeed = document.getElementById("transcript-feed");
    const textInput = document.getElementById("text-input");
    const btnSend = document.getElementById("btn-send");
    const btnMic = document.getElementById("btn-mic");
    const micText = document.getElementById("mic-text");
    const btnStop = document.getElementById("btn-stop");
    const btnClearChat = document.getElementById("btn-clear-chat");
    const btnSettings = document.getElementById("btn-settings");
    const settingsModal = document.getElementById("settings-modal");
    const btnCloseSettings = document.getElementById("btn-close-settings");
    const btnSaveSettings = document.getElementById("btn-save-settings");
    const confirmationBanner = document.getElementById("confirmation-banner");
    const confMessage = document.getElementById("conf-message");
    const btnConfApprove = document.getElementById("btn-conf-approve");
    const btnConfReject = document.getElementById("btn-conf-reject");
    const waveCanvas = document.getElementById("wave-canvas");
    const headerProvider = document.getElementById("header-provider");
    const headerModel = document.getElementById("header-model");

    // Audio Visualizer Setup
    const ctx = waveCanvas.getContext("2d");
    let visualizerAngle = 0;
    let waveAmplitude = 10;
    let isListening = false;
    let recognition = null;
    let wakeWord = "magnus";

    // Initialize Web Speech API for Browser Voice Input
    function initSpeechRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            recognition = new SpeechRecognition();
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.lang = "en-US";

            recognition.onstart = () => {
                isListening = true;
                btnMic.classList.add("listening");
                micText.textContent = "LISTENING";
                setSystemState("LISTENING", "Listening for your command...");
            };

            recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                if (transcript && transcript.trim()) {
                    handleUserVoiceCommand(transcript);
                }
            };

            recognition.onerror = (event) => {
                console.warn("Speech recognition error:", event.error);
                stopListening();
                setSystemState("IDLE", 'Say "Magnus" or type a command');
            };

            recognition.onend = () => {
                stopListening();
            };
        } else {
            console.warn("Web Speech API not supported in this browser.");
        }
    }

    function startListening() {
        if (recognition && !isListening) {
            try {
                recognition.start();
            } catch (e) {
                console.warn("Recognition already started", e);
            }
        }
    }

    function stopListening() {
        isListening = false;
        btnMic.classList.remove("listening");
        micText.textContent = "LISTEN";
        if (recognition) {
            try {
                recognition.stop();
            } catch (e) {}
        }
    }

    function toggleListening() {
        if (isListening) {
            stopListening();
            setSystemState("IDLE", 'Say "Magnus" or type a command');
        } else {
            startListening();
        }
    }

    // Canvas Sound Wave Animation
    function drawVisualizer() {
        ctx.clearRect(0, 0, waveCanvas.width, waveCanvas.height);
        const centerX = waveCanvas.width / 2;
        const centerY = waveCanvas.height / 2;
        const radius = 55;

        ctx.beginPath();
        ctx.strokeStyle = isListening ? "rgba(0, 245, 155, 0.8)" : "rgba(0, 240, 255, 0.6)";
        ctx.lineWidth = 2;

        const points = 60;
        for (let i = 0; i <= points; i++) {
            const angle = (i / points) * Math.PI * 2;
            const wave = Math.sin(angle * 6 + visualizerAngle) * (isListening ? 14 : waveAmplitude);
            const r = radius + wave;
            const x = centerX + Math.cos(angle) * r;
            const y = centerY + Math.sin(angle) * r;

            if (i === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }
        }
        ctx.closePath();
        ctx.stroke();

        visualizerAngle += isListening ? 0.12 : 0.04;
        requestAnimationFrame(drawVisualizer);
    }
    drawVisualizer();

    // State Updates
    function setSystemState(state, caption) {
        statusBadge.textContent = state;
        statusBadge.className = "status-badge state-" + state.toLowerCase();
        if (caption) {
            statusCaption.textContent = caption;
        }

        // Orb pulse adjustments
        if (state === "THINKING") {
            waveAmplitude = 18;
            orbCore.style.boxShadow = "0 0 35px #9d4edd";
        } else if (state === "EXECUTING") {
            waveAmplitude = 22;
            orbCore.style.boxShadow = "0 0 40px #ffb703";
        } else if (state === "SPEAKING") {
            waveAmplitude = 25;
            orbCore.style.boxShadow = "0 0 45px #00f0ff";
        } else if (state === "WAITING_FOR_CONFIRMATION") {
            waveAmplitude = 15;
            orbCore.style.boxShadow = "0 0 40px #ff3366";
        } else {
            waveAmplitude = 6;
            orbCore.style.boxShadow = "0 0 30px rgba(0, 240, 255, 0.5)";
        }
    }

    // Append Message to Feed
    function appendMessage(role, author, content, toolDetails = null) {
        const card = document.createElement("div");
        card.className = `message-card ${role}`;

        const authEl = document.createElement("div");
        authEl.className = "msg-author";
        authEl.textContent = author.toUpperCase();

        const contentEl = document.createElement("div");
        contentEl.className = "msg-content";
        contentEl.textContent = content;

        card.appendChild(authEl);
        card.appendChild(contentEl);

        if (toolDetails) {
            const toolBox = document.createElement("div");
            toolBox.className = "tool-output";
            toolBox.textContent = typeof toolDetails === "string" ? toolDetails : JSON.stringify(toolDetails, null, 2);
            card.appendChild(toolBox);
        }

        transcriptFeed.appendChild(card);
        transcriptFeed.scrollTop = transcriptFeed.scrollHeight;
    }

    // Send Command to Backend
    async function sendCommand(text) {
        if (!text || !text.trim()) return;
        const cleanText = text.trim();
        textInput.value = "";

        appendMessage("user", "You", cleanText);
        setSystemState("THINKING", "Processing command...");

        try {
            const resp = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: cleanText })
            });

            const data = await resp.json();

            if (data.status === "waiting_confirmation") {
                setSystemState("WAITING_FOR_CONFIRMATION", data.response);
                showConfirmation(data.response);
                appendMessage("assistant", "MAGNUS", data.response);
            } else if (data.status === "interrupted") {
                setSystemState("IDLE", "Stopped.");
                appendMessage("system", "MAGNUS", "Action halted by user.");
            } else {
                setSystemState("SPEAKING", data.response);
                appendMessage("assistant", "MAGNUS", data.response);

                // Show executed tools
                if (data.tools_executed && data.tools_executed.length > 0) {
                    for (const t of data.tools_executed) {
                        appendMessage("tool", `TOOL EXECUTED: ${t.name}`, `Success: ${t.success}`);
                    }
                }

                setTimeout(() => {
                    setSystemState("IDLE", 'Say "Magnus" or type a command');
                }, 3000);
            }
        } catch (e) {
            console.error("Fetch error:", e);
            setSystemState("ERROR", "Connection error.");
            appendMessage("system", "ERROR", "Failed to communicate with MAGNUS server.");
        }
    }

    function handleUserVoiceCommand(rawTranscript) {
        let command = rawTranscript.trim();
        // Check if wake word prefixed
        const lower = command.toLowerCase();
        if (lower.startsWith(wakeWord)) {
            command = command.substring(wakeWord.length).replace(/^[,.\s]+/, "");
        }
        sendCommand(command || rawTranscript);
    }

    // Emergency Stop
    async function triggerStop() {
        stopListening();
        setSystemState("IDLE", "Emergency stop triggered.");
        try {
            await fetch("/api/interrupt", { method: "POST" });
        } catch (e) {}
        appendMessage("system", "MAGNUS", "Interrupted.");
    }

    // Confirmation Handlers
    function showConfirmation(msg) {
        confMessage.textContent = msg;
        confirmationBanner.style.display = "flex";
    }

    function hideConfirmation() {
        confirmationBanner.style.display = "none";
    }

    async function handleConfirmation(approved) {
        hideConfirmation();
        setSystemState("EXECUTING", approved ? "Executing approved action..." : "Cancelling action...");

        try {
            const resp = await fetch("/api/confirm", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ approved })
            });
            const data = await resp.json();
            if (data.response) {
                appendMessage("assistant", "MAGNUS", data.response);
            }
            setSystemState("IDLE", 'Say "Magnus" or type a command');
        } catch (e) {
            setSystemState("ERROR", "Confirmation error");
        }
    }

    // Initial Status Check
    async function loadStatus() {
        try {
            const resp = await fetch("/api/status");
            const data = await resp.json();
            headerProvider.textContent = (data.primary_provider || "gemini").toUpperCase();
            headerModel.textContent = data.primary_provider === "gemini" ? data.gemini_model : data.openrouter_model;
            wakeWord = data.wake_word || "magnus";

            // If pending confirmation
            if (data.pending_confirmation) {
                setSystemState("WAITING_FOR_CONFIRMATION", data.pending_confirmation.prompt);
                showConfirmation(data.pending_confirmation.prompt);
            }
        } catch (e) {}
    }

    // Load Memories
    async function loadMemories() {
        const container = document.getElementById("memory-items-container");
        try {
            const resp = await fetch("/api/memories");
            const data = await resp.json();
            container.innerHTML = "";
            const keys = Object.keys(data.memories || {});
            if (keys.length === 0) {
                container.innerHTML = '<div class="dim-text">No stored memories found. Say "Remember that..." to store details.</div>';
                return;
            }
            keys.forEach(k => {
                const item = data.memories[k];
                const div = document.createElement("div");
                div.className = "memory-row";
                div.style.display = "flex";
                div.style.justifyContent = "space-between";
                div.style.padding = "8px 0";
                div.style.borderBottom = "1px solid rgba(255,255,255,0.05)";
                div.innerHTML = `<div><strong style="color:var(--cyan)">${k}:</strong> ${item.value}</div><button class="btn-text-dim" onclick="deleteMemoryKey('${k}')">Delete</button>`;
                container.appendChild(div);
            });
        } catch (e) {}
    }

    // Load Workflows
    async function loadWorkflows() {
        const container = document.getElementById("workflow-items-container");
        try {
            const resp = await fetch("/api/workflows");
            const data = await resp.json();
            container.innerHTML = "";
            const wfs = Object.values(data.workflows || {});
            wfs.forEach(wf => {
                const div = document.createElement("div");
                div.style.padding = "10px";
                div.style.marginBottom = "8px";
                div.style.background = "rgba(0,0,0,0.3)";
                div.style.borderRadius = "8px";
                div.innerHTML = `<div style="font-weight:600;color:var(--cyan)">${wf.name}</div><div style="font-size:0.85rem;color:var(--text-muted)">${wf.description}</div><div style="font-size:0.75rem;color:var(--text-dim)">Triggers: ${wf.triggers ? wf.triggers.join(', ') : wf.name}</div>`;
                container.appendChild(div);
            });
        } catch (e) {}
    }

    // Event Listeners
    btnSend.addEventListener("click", () => sendCommand(textInput.value));
    textInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") sendCommand(textInput.value);
    });

    btnMic.addEventListener("click", toggleListening);
    btnStop.addEventListener("click", triggerStop);
    btnClearChat.addEventListener("click", () => {
        transcriptFeed.innerHTML = "";
        appendMessage("system", "FEED CLEARED", "Transcript cleared.");
    });

    btnConfApprove.addEventListener("click", () => handleConfirmation(true));
    btnConfReject.addEventListener("click", () => handleConfirmation(false));

    // Global Keybindings (Space for Push-to-Talk if not in input box)
    document.addEventListener("keydown", (e) => {
        if (e.code === "Space" && document.activeElement !== textInput && !settingsModal.style.display.includes("flex")) {
            e.preventDefault();
            toggleListening();
        }
        if (e.key === "Escape") {
            triggerStop();
            settingsModal.style.display = "none";
        }
    });

    // Settings Modal
    btnSettings.addEventListener("click", () => {
        settingsModal.style.display = "flex";
        loadMemories();
        loadWorkflows();
    });
    btnCloseSettings.addEventListener("click", () => settingsModal.style.display = "none");

    // Settings Tabs
    document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
            btn.classList.add("active");
            document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
        });
    });

    // Save Settings
    btnSaveSettings.addEventListener("click", async () => {
        const payload = {
            primary_provider: document.getElementById("setting-primary-provider").value,
            fallback_provider: document.getElementById("setting-fallback-provider").value,
            gemini_model: document.getElementById("setting-gemini-model").value,
            openrouter_model: document.getElementById("setting-openrouter-model").value,
            wake_word: document.getElementById("setting-wakeword").value,
            tts_engine: document.getElementById("setting-tts-engine").value,
            tts_rate: parseInt(document.getElementById("setting-tts-rate").value)
        };

        const gKey = document.getElementById("setting-gemini-key").value;
        if (gKey) payload.gemini_api_key = gKey;

        const orKey = document.getElementById("setting-openrouter-key").value;
        if (orKey) payload.openrouter_api_key = orKey;

        try {
            await fetch("/api/config", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            settingsModal.style.display = "none";
            loadStatus();
            appendMessage("system", "SETTINGS", "Configuration updated successfully.");
        } catch (e) {
            alert("Failed to save settings.");
        }
    });

    // TTS Rate Slider
    const rateSlider = document.getElementById("setting-tts-rate");
    const rateVal = document.getElementById("rate-value");
    if (rateSlider && rateVal) {
        rateSlider.addEventListener("input", (e) => {
            rateVal.textContent = `${e.target.value} wpm`;
        });
    }

    // Clear memories button
    document.getElementById("btn-clear-memories").addEventListener("click", async () => {
        if (confirm("Are you sure you want to clear all stored memories?")) {
            await fetch("/api/memories/clear", { method: "POST" });
            loadMemories();
        }
    });

    // Initialize
    initSpeechRecognition();
    loadStatus();
});
