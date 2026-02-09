const app = {
    surveyData: null,
    currentSectionIndex: 0,
    answers: {},
    docNumber: null,
    synth: window.speechSynthesis,
    voiceEnabled: true,
    micEnabled: true, // NEW: Controls only the microphone
    recognition: null,
    isListening: false,
    activeQuestionId: null,
    isProcessingAnswer: false,
    currentAudio: null,
    customAudio: {
        "b_etnia": "ElevenLabs_2026-02-03T20_14_09_Jessica - Natural_pvc_sp106_s59_sb75_se0_b_m2.mp3"
    },

    init: async () => {
        try {
            console.log("Fetching survey data...");
            // Cache bust download link
            const dlBtn = document.querySelector('.btn-download');
            if (dlBtn) dlBtn.href = '/download-data?t=' + Date.now();

            const response = await fetch('/static/survey.json?t=' + Date.now());
            if (!response.ok) throw new Error("HTTP error " + response.status);

            const jsonText = await response.text();
            if (!jsonText) throw new Error("Empty JSON");

            try { app.surveyData = JSON.parse(jsonText); }
            catch (e) { throw new Error("JSON Parse Error: " + e.message); }

            if ('webkitSpeechRecognition' in window) {
                app.recognition = new webkitSpeechRecognition();
                app.recognition.lang = 'es-CO';
                app.recognition.continuous = true;
                app.recognition.interimResults = true;

                app.recognition.onresult = (event) => {
                    if (app.isProcessingAnswer) return;

                    const results = event.results;
                    const latest = results[results.length - 1];
                    const transcript = latest[0].transcript.toLowerCase().trim();
                    const isFinal = latest.isFinal;

                    console.log(`Voice (${isFinal ? 'F' : 'I'}):`, transcript);
                    const debugEl = document.getElementById('voice-debug');
                    if (debugEl) debugEl.innerText = `Escuché: "${transcript}"`;

                    if (app.synth.speaking && transcript.length > 2) app.synth.cancel();
                    if (app.currentAudio && transcript.length > 2) { app.currentAudio.pause(); app.currentAudio = null; }
                    if (app.activeQuestionId && transcript.length > 0) app.checkKeywords(transcript);
                };

                app.recognition.onend = () => {
                    if (app.isListening && !app.isProcessingAnswer) {
                        try { app.recognition.start(); } catch (e) { }
                    } else if (!app.isListening) {
                        document.getElementById('voice-status').classList.remove('listening');
                    }
                };
                app.recognition.onerror = (event) => {
                    console.error("Speech Error:", event.error);
                    if (event.error === 'no-speech' || event.error === 'network') {
                        // Ignore harmless errors, let onend restart it
                    } else {
                        document.getElementById('voice-status').innerHTML = `<i class='fas fa-exclamation-triangle'></i> Error: ${event.error}`;
                    }
                };
            }
            app.voiceEnabled = true;
            app.loadVoices();

        } catch (e) { console.error("Init Error:", e); alert("Error crítico: " + e.message); }
    },

    loadVoices: () => {
        let voices = window.speechSynthesis.getVoices();
        const setBestVoice = () => {
            app.selectedVoice = voices.find(v => v.name.includes("Google español") || v.name.includes("Google Español"));
            if (!app.selectedVoice) app.selectedVoice = voices.find(v => v.name.includes("Sabina"));
            if (!app.selectedVoice) app.selectedVoice = voices.find(v => v.lang.includes('es-'));
        };
        if (voices.length > 0) setBestVoice();
        else window.speechSynthesis.onvoiceschanged = setBestVoice;
    },

    toggleMic: () => {
        app.micEnabled = !app.micEnabled;
        const statusDiv = document.getElementById('voice-status');

        if (app.micEnabled) {
            statusDiv.innerHTML = `<i class="fas fa-microphone"></i> Activando...`;
            if (!app.synth.speaking) app.listen();
        } else {
            statusDiv.innerHTML = `<i class="fas fa-microphone-slash"></i> Micrófono Desactivado`;
            statusDiv.classList.remove('listening');
            app.isListening = false;
            if (app.recognition) app.recognition.stop();
        }
    },

    listen: () => {
        if (!app.voiceEnabled || !app.recognition || !app.micEnabled) {
            if (!app.micEnabled) {
                document.getElementById('voice-status').innerHTML = `<i class="fas fa-microphone-slash"></i> Micrófono Desactivado`;
            }
            return;
        }
        if (app.isListening || app.isProcessingAnswer) return;

        try {
            app.isListening = true;
            app.recognition.start();
            document.getElementById('voice-status').classList.add('listening');
            document.getElementById('voice-status').innerHTML = `<i class="fas fa-microphone"></i> Escuchando...`;
        } catch (e) { console.log("Mic start error:", e); }
    },

    checkKeywords: (text) => {
        if (app.isProcessingAnswer) return;

        // 1. Identify Context (Active Question Type)
        const qId = app.activeQuestionId;
        let qType = 'bool'; // default
        let block = null;

        if (qId) {
            block = document.getElementById(`block-${qId}`);
            if (block) {
                if (block.innerHTML.includes('numbered-options-grid')) qType = 'dropdown';
                else if (block.innerHTML.includes('range')) qType = 'range';
            }
        }

        // Normalize text
        const cleanText = text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

        // 2. Number Parsing (Universal Helper)
        const mapping = {
            "uno": 1, "un": 1, "primero": 1, "1": 1, "una": 1, "primera": 1, "opcion 1": 1, "numero 1": 1,
            "dos": 2, "segundo": 2, "2": 2, "segunda": 2,
            "tres": 3, "tercero": 3, "3": 3, "tercera": 3,
            "cuatro": 4, "cuarto": 4, "4": 4, "cuarta": 4,
            "cinco": 5, "quinto": 5, "5": 5, "quinta": 5,
            "seis": 6, "sexto": 6, "6": 6, "sexta": 6,
            "siete": 7, "7": 7, "ocho": 8, "8": 8, "nueve": 9, "9": 9, "diez": 10, "cero": 0
        };

        let num = parseInt(text);
        if (isNaN(num)) {
            if (text === 'uno' || text === 'un' || text.endsWith(' uno') || text.startsWith('uno ')) {
                num = 1;
            } else {
                for (let k in mapping) {
                    const regex = new RegExp(`\\b${k}\\b`, 'i');
                    if (regex.test(text) || text === k) {
                        num = mapping[k];
                        break;
                    }
                }
            }
        }


        // VISUAL DEBUG: Help user know what was heard
        const statusDiv = document.getElementById('voice-status');
        if (statusDiv) {
            statusDiv.innerHTML = `<i class='fas fa-ear-listen'></i> Escuché: "${cleanText}"...`;
            statusDiv.classList.add('listening');
        }

        // 3. LOGIC BY TYPE

        // --- CASE A: SLIDER / RANGE (Strictly Numbers 1-6) ---
        if (qType === 'range') {
            if (!isNaN(num) && num >= 1 && num <= 6) {
                app.commitVoiceAnswer(num, 'slider');
            } else {
                console.log(`Ignored '${cleanText}' in Range Question`);
                // Optionally feedback
            }
            return;
        }

        // --- CASE B: DROPDOWN (Numbers OR Text Match) ---
        if (qType === 'dropdown') {
            const options = Array.from(block.querySelectorAll('.option-text'));

            // B1. Number Match
            if (!isNaN(num)) {
                app.commitVoiceOption(qId, num);
                return;
            }

            // B2. Text Match (Fuzzy)
            const matchIdx = options.findIndex(optSpan => {
                const optText = optSpan.innerText.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
                return cleanText.includes(optText) || optText.includes(cleanText);
            });

            if (matchIdx !== -1) {
                app.commitVoiceOption(qId, matchIdx + 1);
            }
            return;
        }

        // --- CASE C: BOOLEAN (Default) ---
        // Accepts "Si"/"No" and "Uno" (as True? or ignore?)
        // Usually Boolean questions don't show "Uno" instructions, but users might say it.
        // Let's stick to strict Si/No for now.

        if (cleanText.includes("si") || cleanText.includes("claro") || cleanText.includes("por supuesto") || cleanText.includes("correcto")) {
            app.commitVoiceAnswer(true); return;
        }

        if (/\bno\b/.test(cleanText) || cleanText === 'no' || cleanText.includes("nunca") || cleanText.includes("jamás")) {
            app.commitVoiceAnswer(false); return;
        }
    },

    commitVoiceAnswer: (val, type = 'bool') => {
        if (app.isProcessingAnswer) return;
        app.isProcessingAnswer = true;

        if (app.recognition) app.recognition.stop();
        app.isListening = false;
        app.synth.cancel();

        const qId = app.activeQuestionId;
        if (!qId) { app.isProcessingAnswer = false; return; }

        document.getElementById('voice-status').innerHTML = `<i class='fas fa-check'></i> OK: ${val === true ? 'Sí' : (val === false ? 'No' : val)}`;
        document.getElementById('voice-status').classList.remove('listening');

        setTimeout(() => {
            const blocks = Array.from(document.querySelectorAll('.question-block'));
            const idx = blocks.findIndex(b => b.id === `block-${qId}`);

            if (type === 'slider') app.setAnswer(qId, val, 'slider', idx);
            else app.setAnswerBool(qId, val, idx);
        }, 150);
    },

    commitVoiceOption: (qId, num) => {
        if (app.isProcessingAnswer) return;

        const block = document.getElementById(`block-${qId}`);
        const opts = block.querySelectorAll('.option-card');

        if (num >= 1 && num <= opts.length) {
            app.isProcessingAnswer = true;
            if (app.recognition) app.recognition.stop();
            app.isListening = false;
            app.synth.cancel();

            const selectedOpt = opts[num - 1];
            const val = selectedOpt.dataset.value;
            const blocks = Array.from(document.querySelectorAll('.question-block'));
            const idx = blocks.findIndex(b => b.id === `block-${qId}`);

            document.getElementById('voice-status').innerHTML = `<i class='fas fa-check'></i> Opción ${num}`;
            document.getElementById('voice-status').classList.remove('listening');

            setTimeout(() => {
                app.setAnswer(qId, val, 'dropdown', idx);
            }, 150);
        }
    },

    speak: (text, forceBargeIn = false, qId = null) => {
        if (!app.voiceEnabled) return;

        app.synth.cancel();
        if (app.currentAudio) {
            app.currentAudio.pause(); // Ensure previous is stopped
            app.currentAudio = null;
        }

        // Check for custom audio file
        if (qId && app.customAudio[qId]) {
            const filename = app.customAudio[qId];
            const audio = new Audio('/static/' + filename);
            app.currentAudio = audio;

            audio.play().catch(e => console.error("Audio play error:", e));

            if (forceBargeIn) {
                // Allow barge-in: Start listening shortly after audio starts
                setTimeout(() => {
                    if (!app.isProcessingAnswer) app.listen();
                }, 1000);
            }

            // Cleanup when finished
            audio.onended = () => {
                app.currentAudio = null;
            };
            return;
        }

        if (!text) return;

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'es-LA';
        if (app.selectedVoice) utterance.voice = app.selectedVoice;
        utterance.rate = 1.15;

        if (forceBargeIn) {
            setTimeout(() => {
                if (!app.isProcessingAnswer) app.listen();
            }, 1200);
        }
        app.synth.speak(utterance);
    },

    setAnswer: (id, val, type, idx) => {
        app.answers[id] = val;

        if (type === 'dropdown') {
            const block = document.getElementById(`block-${id}`);
            if (block) {
                block.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
                const matchingCard = Array.from(block.querySelectorAll('.option-card')).find(c => c.dataset.value === val);
                if (matchingCard) matchingCard.classList.add('selected');
            }
        } else if (type === 'slider') {
            document.getElementById(`val-${id}`).innerText = val;
            const rangeInput = document.querySelector(`#block-${id} input[type=range]`);
            if (rangeInput) rangeInput.value = val;
            const w = document.getElementById(`wrapper-${id}`);
            if (w) w.classList.add('selected');
        }

        app.updateVisibility();
        setTimeout(() => app.autoAdvance(idx), 800);
    },

    setAnswerBool: (id, val, idx) => {
        app.answers[id] = val;
        const block = document.getElementById(`block-${id}`);
        if (block) {
            block.querySelectorAll('.game-btn').forEach(b => b.classList.remove('active'));
            if (val) block.querySelector('.btn-yes').classList.add('active');
            else block.querySelector('.btn-no').classList.add('active');
        }
        app.updateVisibility();
        setTimeout(() => app.autoAdvance(idx), 800);
    },

    autoAdvance: (currentIdx) => {
        app.isProcessingAnswer = false;

        const blocks = document.querySelectorAll('.question-block');
        let nextBlock = null;
        for (let i = 0; i < blocks.length; i++) {
            if (i > currentIdx && blocks[i].style.display !== 'none') {
                nextBlock = blocks[i];
                break;
            }
        }

        if (nextBlock) {
            const qId = nextBlock.id.replace('block-', '');
            app.setFocus(qId);
            const text = nextBlock.querySelector('h3').innerText;
            const statusDiv = document.getElementById('voice-status');

            if (nextBlock.innerHTML.includes('numbered-options-grid')) {
                const options = nextBlock.querySelectorAll('.option-card');
                statusDiv.innerHTML = `<i class='fas fa-list-ol'></i> Di el número (1-${options.length})`;
            }
            else if (nextBlock.innerHTML.includes('range')) {
                statusDiv.innerHTML = `<i class='fas fa-sort-numeric-up'></i> Di un número del 1 al 6`;
            }
            else {
                statusDiv.innerHTML = `<i class='fas fa-check'></i> Di "Sí" o "No"`;
            }
            app.speak(text, true, qId);
        } else {
            app.speak("Sección completada.");
            setTimeout(app.nextSection, 1000);
        }
    },

    setFocus: (id) => {
        document.querySelectorAll('.question-block').forEach(el => el.classList.remove('active-focus'));
        const block = document.getElementById(`block-${id}`);
        if (block) {
            block.classList.add('active-focus');
            app.activeQuestionId = id;
            block.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    },

    evaluateCondition: (condStr) => {
        if (!condStr) return true;
        try {
            const parts = condStr.split('===');
            if (parts.length !== 2) return true;
            const name = parts[0].trim();
            let val = parts[1].trim();
            if (val === 'true') val = true; if (val === 'false') val = false;
            return app.answers[name] === val;
        } catch (e) { return true; }
    },

    updateVisibility: () => {
        const blocks = document.querySelectorAll('.question-block');
        blocks.forEach(b => {
            const cond = b.dataset.condition;
            if (cond) {
                const show = app.evaluateCondition(cond);
                b.style.display = show ? 'block' : 'none';
            } else {
                b.style.display = 'block';
            }
        });
    },

    nextSection: () => app.renderSection(app.currentSectionIndex + 1),
    prevSection: () => { if (app.currentSectionIndex > 0) app.renderSection(app.currentSectionIndex - 1); },

    startSession: async () => {
        if (!app.surveyData) { try { await app.init(); } catch (e) { return; } }
        const doc = document.getElementById('doc-input').value;
        if (!doc) { alert("Ingrese su número de documento."); return; }

        // Loading state
        const btn = document.querySelector('.btn-start');
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Buscando...';
        btn.disabled = true;

        try {
            const response = await fetch('/init-session', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ numero_documento: doc })
            });

            if (!response.ok) throw new Error("Usuario no encontrado en la base de datos ni en Zoho.");

            const data = await response.json();

            // Populate Profile Card - 24 Fields
            document.getElementById('p-tipo').innerText = data.tipo_documento || "-";
            document.getElementById('p-doc').innerText = data.numero_documento || doc;
            document.getElementById('p-nombres').innerText = data.nombres || "-";
            document.getElementById('p-apell1').innerText = data.primer_apellido || "-";
            document.getElementById('p-apell2').innerText = data.segundo_apellido || "-";
            document.getElementById('p-nac').innerText = data.fecha_nacimiento || "-";
            document.getElementById('p-sexo').innerText = data.sexo || "-";
            document.getElementById('p-edad').innerText = data.edad || "-";
            document.getElementById('p-rango').innerText = data.rango_edad || "-";
            document.getElementById('p-email').innerText = data.email || "-";
            document.getElementById('p-tel').innerText = data.telefono || "-";
            document.getElementById('p-dir').innerText = data.direccion || "-";

            document.getElementById('p-ciudad').innerText = data.ciudad || "-";
            document.getElementById('p-ciudad').innerText = data.ciudad || "-";
            document.getElementById('p-localidad').innerText = data.localidad || "-";
            document.getElementById('p-depto').innerText = data.departamento || "-";
            document.getElementById('p-depto').innerText = data.departamento || "-";
            document.getElementById('p-etnia').innerText = data.etnia || "-";
            document.getElementById('p-sisben').innerText = data.sisben || "-";
            document.getElementById('p-sisben-g').innerText = data.sisben_grupo_a || "-"; // Just showing group A for now as primary
            document.getElementById('p-jefe').innerText = data.jefe_hogar || "-";
            document.getElementById('p-discap').innerText = data.discapacidad || "-";
            document.getElementById('p-lgbti').innerText = data.lgbti || "-";
            document.getElementById('p-trata').innerText = data.victima_trata || "-";
            document.getElementById('p-violencia').innerText = data.victima_violencia || "-";
            document.getElementById('p-exp').innerText = data.fecha_expedicion || "-";

            // Show Profile Section, Hide Login
            app.docNumber = doc;
            document.getElementById('section-login').style.display = 'none';
            document.getElementById('section-profile').style.display = 'block';

            app.speak(`Hola ${data.nombres}, por favor confirma tus datos.`);

        } catch (e) {
            alert(e.message);
            btn.innerHTML = 'Continuar <i class="fas fa-arrow-right"></i>';
            btn.disabled = false;
        }
    },

    confirmProfile: () => {
        document.getElementById('section-profile').style.display = 'none';
        document.getElementById('section-survey').style.display = 'block';
        document.getElementById('nav-actions').style.display = 'flex';

        if (app.synth.ctx && app.synth.ctx.state === 'suspended') app.synth.ctx.resume();
        setTimeout(() => { if (app.surveyData) app.renderSection(0); }, 100);
    },

    renderSection: (index) => {
        app.currentSectionIndex = index;
        const section = app.surveyData[index];
        if (!section) { return app.submitSurvey(); }

        document.getElementById('section-title').innerHTML = `${section.titulo}`;
        const container = document.getElementById('questions-container');
        container.innerHTML = '';

        section.preguntas.forEach((q, idx) => {
            const qDiv = document.createElement('div');
            qDiv.className = 'question-block glass-panel';
            qDiv.id = `block-${q.id}`;
            qDiv.dataset.condition = q.condicion_visible || "";

            qDiv.innerHTML = `<h3 onclick="app.manualFocus('${q.id}', '${q.pregunta}')">${q.pregunta}</h3>`;

            if (q.tipo === 'dropdown') {
                let optionsHtml = q.opciones.map((opt, i) => `
                    <div class="option-card" onclick="app.setAnswer('${q.id}', '${opt}', 'dropdown', ${idx})" data-value="${opt}">
                        <div class="option-number-badge">${i + 1}</div>
                        <div class="option-text">${opt}</div>
                    </div>
                `).join('');
                qDiv.innerHTML += `<div class="numbered-options-grid">${optionsHtml}</div>`;
            }
            else if (q.tipo === 'boolean') {
                const val = app.answers[q.id];
                const ay = val === true ? 'active' : ''; const an = val === false ? 'active' : '';
                qDiv.innerHTML += `
                    <div class="game-btn-group">
                        <div class="game-btn btn-yes ${ay}" onclick="app.setAnswerBool('${q.id}', true, ${idx})">SÍ</div>
                        <div class="game-btn btn-no ${an}" onclick="app.setAnswerBool('${q.id}', false, ${idx})">NO</div>
                    </div>`;
            }
            else if (q.tipo.startsWith('heatmap') || q.tipo.startsWith('slider')) {
                const val = app.answers[q.id] || 1;
                qDiv.innerHTML += `
                    <div class="range-wrapper" id="wrapper-${q.id}">
                        <div class="slider-header"><span class="value-bubble" id="val-${q.id}">${val}</span></div>
                        <input type="range" min="1" max="6" value="${val}" onchange="app.setAnswer('${q.id}', this.value, 'slider', ${idx})" oninput="document.getElementById('val-${q.id}').innerText=this.value">
                    </div>`;
            }
            container.appendChild(qDiv);
        });

        // Debug box
        if (!document.getElementById('voice-debug')) {
            const dbg = document.createElement('div');
            dbg.id = 'voice-debug';
            dbg.style.position = 'fixed'; dbg.style.bottom = '5px'; dbg.style.left = '5px'; dbg.style.fontSize = '10px'; dbg.style.opacity = '0.6';
            document.body.appendChild(dbg);
        }

        app.updateVisibility();
        window.scrollTo({ top: 0, behavior: 'smooth' });

        app.speak(section.titulo);
        setTimeout(() => app.autoAdvance(-1), 1200);
    },

    manualFocus: (id, text) => { app.setFocus(id); app.speak(text, true, id); },

    submitSurvey: async () => {
        app.speak("Encuesta finalizada. Gracias.");
        document.getElementById('section-survey').innerHTML = "<h2 style='text-align:center'>Guardando...</h2>";
        try {

            const response = await fetch('/submit-survey', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ numero_documento: app.docNumber, survey_responses: app.answers })
            });

            if (!response.ok) throw new Error(`HTTP Error: ${response.status}`);

            const data = await response.json();
            console.log("Submit Response:", data);

            if (data.status === 'success') {
                document.getElementById('section-survey').style.display = 'none';
                document.getElementById('section-results').style.display = 'block';
                document.getElementById('nav-actions').style.display = 'none';
                document.getElementById('res-psico').innerText = data.results.ruta_psicosocial.nombre || "_";
                document.getElementById('res-tec').innerText = data.results.ruta_tecnica.nombre || "_";
                document.getElementById('res-bland').innerText = data.results.ruta_blanda.nombre || "_";
                document.getElementById('res-bar').innerText = data.results.ruta_barreras.nombre || "_";

                if (document.getElementById('just-psico')) document.getElementById('just-psico').innerText = data.results.ruta_psicosocial.justificacion || "";
                if (document.getElementById('just-tec')) document.getElementById('just-tec').innerText = data.results.ruta_tecnica.justificacion || "";
                if (document.getElementById('just-bland')) document.getElementById('just-bland').innerText = data.results.ruta_blanda.justificacion || "";
                if (document.getElementById('just-bar')) document.getElementById('just-bar').innerText = data.results.ruta_barreras.justificacion || "";
            } else {
                throw new Error(data.message || "Error desconocido al guardar");
            }
        } catch (e) {
            console.error("Submit Error:", e);
            document.getElementById('section-survey').innerHTML = `<h2>Error al guardar</h2><p>${e.message}</p><button onclick="location.reload()">Reintentar</button>`;
        }
    }
};
window.onload = app.init;
