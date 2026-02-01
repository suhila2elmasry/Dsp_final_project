document.getElementById('audioInput').addEventListener('change', function() {
    let fileName = this.files[0] ? this.files[0].name : "No file chosen";
    document.getElementById('fileName').textContent = fileName;
});

async function uploadHum() {
    const fileInput = document.getElementById('audioInput');
    const loadingDiv = document.getElementById('loading');
    const resultsDiv = document.getElementById('results');
    const list = document.getElementById('resultsList');
    const humAudioDiv = document.getElementById('humAudioContainer');

    if (fileInput.files.length === 0) {
        alert("Please select a file first!");
        return;
    }

    // Reset UI
    loadingDiv.classList.remove('hidden');
    resultsDiv.classList.add('hidden');
    humAudioDiv.innerHTML = ""; // Clear old hum player
    list.innerHTML = "";

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    try {
        const response = await fetch('/identify', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            // 1. Show the user's own humming
            humAudioDiv.innerHTML = `
                <p style="margin-bottom:5px">Your Hum:</p>
                <audio controls src="/uploads/${data.hum_filename}"></audio>
            `;

            // 2. Show the matched songs
            data.matches.forEach(match => {
                const li = document.createElement('li');

                // HTML for the list item: Song Name + Audio Player + Score
                li.innerHTML = `
                    <div class="song-info">
                        <span class="song-name">${match.name}</span>
                        <br>
                        <audio controls src="/songs/${match.name}" style="height: 30px; margin-top: 5px;"></audio>
                    </div>
                    <span class="score">Dist: ${match.score.toFixed(3)}</span>
                `;
                list.appendChild(li);
            });
            resultsDiv.classList.remove('hidden');
        } else {
            alert("Error: " + data.error);
        }

    } catch (error) {
        console.error('Error:', error);
        alert("An error occurred connecting to the server.");
    } finally {
        loadingDiv.classList.add('hidden');
    }
}