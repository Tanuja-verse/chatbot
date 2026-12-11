
// ======================================
// VTU SMART ASSISTANT
// Chatbot JavaScript
// ======================================

const chatBox = document.getElementById("chat-box");
const userInput = document.getElementById("user-input");

// Get Django CSRF Token
function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");

        for (let cookie of cookies) {
            cookie = cookie.trim();

            if (cookie.startsWith(name + "=")) {
                cookieValue = decodeURIComponent(
                    cookie.substring(name.length + 1)
                );
                break;
            }
        }
    }

    return cookieValue;
}


// Display messages safely
function displayMessage(message, sender) {
    const messageDiv = document.createElement("div");

    messageDiv.className =
        sender === "user" ? "user-message" : "bot-message";

    messageDiv.textContent = message;

    chatBox.appendChild(messageDiv);
    chatBox.scrollTop = chatBox.scrollHeight;

    return messageDiv;
}


// Send message to Django backend
async function sendMessage() {

    const message = userInput.value.trim();

    if (!message) return;

    if (message.length > 1000) {
        displayMessage(
            "Please enter a question with fewer than 1000 characters.",
            "bot"
        );
        return;
    }

    displayMessage(message, "user");
    userInput.value = "";

    const loadingMessage = displayMessage(
        "VTU Assistant is typing...",
        "bot"
    );

    try {

        const csrfToken = getCookie("csrftoken");

        const response = await fetch("/chat/", {
            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken || ""
            },

            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.response || `Server error: ${response.status}`
            );
        }

        loadingMessage.textContent =
            data.response || "No response received from the assistant.";

        if (data.source) {

            const link = document.createElement("a");

            link.href = data.source;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "View Official VTU Information";

            loadingMessage.appendChild(
                document.createElement("br")
            );

            loadingMessage.appendChild(link);
        }

    } catch (error) {

        console.error("VTU Chatbot Error:", error);

        loadingMessage.textContent =
            "Unable to connect to VTU Assistant. Error: " +
            error.message;
    }

    chatBox.scrollTop = chatBox.scrollHeight;
}


// Quick suggestion buttons
function sendSuggestion(message) {
    userInput.value = message;
    sendMessage();
}


// Press Enter to send message
userInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        event.preventDefault();
        sendMessage();
    }

});
