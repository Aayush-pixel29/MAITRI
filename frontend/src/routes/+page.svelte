<script>
    import { onMount } from 'svelte';

    let videoElement;
    let backgroundVideoElement;
    let ws;
    let mediaStream;
    let audioContext;
    let scriptProcessor;

    // --- State Variables ---
    let facialEmotion = { emotion: '...', confidence: 0 };
    let speechEmotion = { emotion: '...', confidence: 0 };
    let auraResponses = [];
    let status = 'Initializing...';
    let statusColor = 'text-yellow-500';
    let missionContext = 'normal';

    // --- NEW: Reactive variable for the Orb's status ---
    let orbClass = 'orb-neutral';
    $: {
        const emotion = facialEmotion.emotion.toLowerCase();
        if (emotion === 'happy') {
            orbClass = 'orb-happy';
        } else if (emotion === 'sad') {
            orbClass = 'orb-sad';
        } else if (emotion === 'angry' || emotion === 'fear' || emotion === 'stressed') {
            orbClass = 'orb-stressed';
        } else {
            orbClass = 'orb-neutral';
        }
    }

    // ... (The rest of your script, including constants and functions, remains exactly the same) ...
    const WS_URL = 'ws://localhost:8000/ws';
    const FRAME_INTERVAL = 500;
    const AUDIO_CHUNK_INTERVAL = 500;
    let videoIntervalId;
    let audioIntervalId;

    onMount(() => {
        if (typeof window !== 'undefined') {
            setupWebSocket();
        }
        return () => {
            if (ws) ws.close();
            stopStreaming();
        };
    });

    function setupWebSocket() {
        status = 'Connecting...';
        statusColor = 'text-yellow-500';
        ws = new WebSocket(WS_URL);

        ws.onopen = () => {
            status = 'Connected';
            statusColor = 'text-green-500';
            startStreaming();
        };

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.facial_emotion) facialEmotion = data.facial_emotion;
            if (data.speech_emotion) speechEmotion = data.speech_emotion;
            if (data.aura_response) {
                const newResponse = { text: data.aura_response, timestamp: new Date() };
                auraResponses = [newResponse, ...auraResponses];
                speak(newResponse.text);
            }
        };

        ws.onclose = () => {
            status = 'Disconnected. Retrying...';
            statusColor = 'text-red-500';
            stopStreaming();
            setTimeout(setupWebSocket, 3000);
        };

        ws.onerror = () => {
            status = 'Connection Error';
            statusColor = 'text-red-500';
            ws.close();
        };
    }

    async function startStreaming() {
        try {
            if (!mediaStream) {
                mediaStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
                videoElement.srcObject = mediaStream;
                backgroundVideoElement.srcObject = mediaStream;
            }
            // ... (rest of startStreaming is the same)
            const canvas = document.createElement('canvas');
            const context = canvas.getContext('2d');
            videoIntervalId = setInterval(() => {
                if (ws.readyState !== WebSocket.OPEN) return;
                canvas.width = videoElement.videoWidth;
                canvas.height = videoElement.videoHeight;
                context.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
                const dataUrl = canvas.toDataURL('image/jpeg', 0.7);
                ws.send(JSON.stringify({ video: dataUrl, context: missionContext }));
            }, FRAME_INTERVAL);

            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const source = audioContext.createMediaStreamSource(mediaStream);
            scriptProcessor = audioContext.createScriptProcessor(4096, 1, 1);

            let audioBuffer = [];
            scriptProcessor.onaudioprocess = (event) => {
                audioBuffer.push(...event.inputBuffer.getChannelData(0));
            };
            source.connect(scriptProcessor);
            scriptProcessor.connect(audioContext.destination);

            audioIntervalId = setInterval(() => {
                if (ws.readyState !== WebSocket.OPEN || audioBuffer.length === 0) return;
                const audioChunk = new Float32Array(audioBuffer);
                audioBuffer = [];

                const buffer = audioChunk.buffer;
                const base64String = btoa(String.fromCharCode.apply(null, new Uint8Array(buffer)));
                ws.send(JSON.stringify({ audio: base64String, context: missionContext }));
            }, AUDIO_CHUNK_INTERVAL);
        } catch (err) {
            alert('Could not access camera or microphone. Please check permissions and refresh.');
            status = 'Permission Denied';
            statusColor = 'text-red-500';
        }
    }

    function stopStreaming() {
        clearInterval(videoIntervalId);
        clearInterval(audioIntervalId);
        if (mediaStream) {
            mediaStream.getTracks().forEach((track) => track.stop());
            mediaStream = null;
        }
        if (audioContext) {
            audioContext.close();
            audioContext = null;
        }
    }

    function formatTime(date) {
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    function speak(text) {
        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = 'en-US';
            window.speechSynthesis.speak(utterance);
        }
    }

    function playMessageFromHome() {
        const messageText = "Hey, we're thinking of you up there. We're so proud of everything you're doing. Look out the window and see the stars for us. We love you.";
        const newResponse = { text: messageText, timestamp: new Date() };
        auraResponses = [newResponse, ...auraResponses];
        speak(messageText);
    }
</script>

<svelte:head>
    <title>MAITRI Companion</title>
</svelte:head>

<div class="video-background">
    <video bind:this={backgroundVideoElement} autoplay loop muted playsinline class="transform -scale-x-100"></video>
</div>

<main class="relative z-10 bg-transparent text-gray-200 min-h-screen flex flex-col md:flex-row p-4 gap-4">
    <div class="w-full md:w-2/3 flex flex-col bg-gray-800 bg-opacity-80 backdrop-blur-sm rounded-lg shadow-2xl p-4 gap-4">
        <div class="relative w-full aspect-video bg-black rounded-md overflow-hidden ring-2 ring-gray-700">
            <video bind:this={videoElement} autoplay muted class="w-full h-full object-cover transform -scale-x-100"></video>
            <div class="absolute top-2 left-2 bg-black bg-opacity-60 px-3 py-1 rounded-full text-sm font-semibold">
                Status: <span class={statusColor}>{status}</span>
            </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div class="bg-gray-700 bg-opacity-70 p-4 rounded-lg text-center">
                <p class="text-sm text-gray-400 uppercase tracking-wider font-semibold">Facial Emotion</p>
                <p class="text-3xl font-bold capitalize mt-1 text-cyan-400">{facialEmotion.emotion}</p>
                <p class="text-xs text-gray-500">Confidence: {Math.round(facialEmotion.confidence * 100)}%</p>
            </div>
            <div class="bg-gray-700 bg-opacity-70 p-4 rounded-lg text-center">
                <p class="text-sm text-gray-400 uppercase tracking-wider font-semibold">Vocal Tone</p>
                <p class="text-3xl font-bold capitalize mt-1 text-fuchsia-400">{speechEmotion.emotion}</p>
                <p class="text-xs text-gray-500">Confidence: {Math.round(speechEmotion.confidence * 100)}%</p>
            </div>
        </div>
    </div>
    <div class="w-full md:w-1/3 flex flex-col bg-gray-800 bg-opacity-80 backdrop-blur-sm rounded-lg shadow-2xl p-4">
        <div class="flex items-center gap-4 border-b border-gray-700 pb-3 mb-4">
            <div class="w-16 h-16 flex-shrink-0">
                <div class="status-orb {orbClass}"></div>
            </div>
            <div>
                <h2 class="text-xl font-bold">MAITRI Companion</h2>
                <p class="text-sm text-gray-400">Ambient AI Wellness System</p>
            </div>
        </div>
        <div class="flex-grow overflow-y-auto pr-2 flex flex-col-reverse">
            <ul class="space-y-4">
                {#each auraResponses as response}
                    <li class="flex flex-col items-start animate-fade-in">
                        <div class="bg-indigo-600 bg-opacity-70 rounded-lg rounded-bl-none p-3 max-w-xs shadow-lg">
                            <p>{response.text}</p>
                        </div>
                        <span class="text-xs text-gray-500 mt-1">{formatTime(response.timestamp)}</span>
                    </li>
                {/each}
                {#if auraResponses.length === 0}
                    <li class="text-center text-gray-500 py-10">Awaiting interaction...</li>
                {/if}
            </ul>
        </div>
        <div class="mt-4 pt-4 border-t border-gray-700">
            <label for="context-selector" class="block text-sm font-medium text-gray-400 mb-2">Demo Story Controls</label>
            <select bind:value={missionContext} id="context-selector" class="bg-gray-700 border border-gray-600 text-white text-sm rounded-lg focus:ring-indigo-500 focus:border-indigo-500 block w-full p-2.5">
                <option value="normal">Scenario: Normal Operations</option>
                <option value="pre_spacewalk">Scenario: Pre-Spacewalk Stress</option>
                <option value="post_family_call">Scenario: Post-Family Call</option>
                <option value="fatigue">Trigger: Physical Fatigue</option>
                <option value="headache">Trigger: Physical Discomfort</option>
            </select>
            <button on:click={playMessageFromHome} class="mt-4 w-full bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-2 px-4 rounded-lg">
                ❤️ Play Message from Home
            </button>
        </div>
    </div>
</main>

<style>
    /* --- CSS for the Status Orb --- */
    .status-orb {
        width: 100%;
        height: 100%;
        border-radius: 50%;
        transition: all 0.5s ease-in-out;
        box-shadow: 0 0 10px rgba(255, 255, 255, 0.2);
    }
    .orb-neutral {
        background-color: #3b82f6; /* Blue */
        box-shadow: 0 0 20px #3b82f6;
        animation: breathe 4s ease-in-out infinite;
    }
    .orb-happy {
        background-color: #22c55e; /* Green */
        box-shadow: 0 0 25px #22c55e;
        animation: breathe 3s ease-in-out infinite;
    }
    .orb-stressed {
        background-color: #ef4444; /* Red */
        box-shadow: 0 0 30px #ef4444;
        animation: pulse 1.5s ease-in-out infinite;
    }
    .orb-sad {
        background-color: #8b5cf6; /* Purple */
        box-shadow: 0 0 20px #8b5cf6;
        animation: breathe 6s ease-in-out infinite;
    }

    /* --- Keyframe animations for the Orb --- */
    @keyframes breathe {
        0%, 100% { transform: scale(0.95); opacity: 0.8; }
        50% { transform: scale(1.05); opacity: 1; }
    }
    @keyframes pulse {
        0%, 100% { transform: scale(0.98); }
        50% { transform: scale(1.02); }
    }
    
    /* --- CSS for the video background --- */
    .video-background {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        z-index: -1;
        overflow: hidden;
    }
    .video-background video {
        width: 100%;
        height: 100%;
        object-fit: cover;
        filter: blur(20px) brightness(0.6);
    }
    
    /* --- NEW: CSS for the "Living AI" background on the right panel --- */
    .w-full.md\:w-1\/3 {
        background-image: url('/ai_brain.gif');
        background-size: cover;
        background-position: center;
        background-blend-mode: screen; /* This helps blend it with the dark background */
    }

    /* --- Animation for new messages --- */
    @keyframes fade-in { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
    .animate-fade-in { animation: fade-in 0.5s ease-out forwards; }
</style>