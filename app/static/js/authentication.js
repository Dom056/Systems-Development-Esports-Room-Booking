import { initializeApp } from "https://www.gstatic.com/firebasejs/12.19.0/firebase-app.js";

import {
    getAuth,
    GoogleAuthProvider,
    signInWithPopup,
    signOut,
    setPersistence,
    inMemoryPersistence
} from "https://www.gstatic.com/firebasejs/12.19.0/firebase-auth.js";

const firebaseConfig = {
  apiKey: "AIzaSyAfd3vRuuCg8nP1dFRXYvPhTpR0qfeRISA",
  authDomain: "esports-room-booking-system.firebaseapp.com",
  projectId: "esports-room-booking-system",
  storageBucket: "esports-room-booking-system.firebasestorage.app",
  messagingSenderId: "39153637800",
  appId: "1:39153637800:web:1f74f510dbe4343a31a59d"
};

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const provider = new GoogleAuthProvider();

const loginBtn = document.getElementById("loginBtn");
const logoutBtn = document.getElementById("logoutBtn");
const status = document.getElementById("status");

let csrfToken = "";

async function prepareCsrf() {
    const response = await fetch("/api/csrf", {
        credentials: "same-origin",
        cache: "no-store"
    });

    if (!response.ok) {
        throw new Error("Failed to retrieve CSRF token");
    }

    const data = await response.json();
    csrfToken = data.csrfToken;
}

async function loadUser() {
    const response = await fetch("/api/me", {
        credentials: "same-origin",
        cache: "no-store"
    });

    if (response.status === 401) {
        loginBtn.hidden = false;
        logoutBtn.hidden = true;
        status.textContent = "Not logged in";
        return;
    }

    if (!response.ok) {
        throw new Error("Failed to retrieve user");
    }

    const user = await response.json();

    loginBtn.hidden = true;
    logoutBtn.hidden = false;
    status.textContent = `Logged in as ${user.email}`;
}

// Event listeners for login and logout buttons
loginBtn.addEventListener("click", async () => {
    try {
        await setPersistence(auth, inMemoryPersistence);

        const result = await signInWithPopup(auth, provider);
        const idToken = await result.user.getIdToken();

        const response = await fetch("/api/session/login", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            },
            body: JSON.stringify({ idToken })
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.error || "Login failed");
        }

        await loadUser();

    } catch (error) {
        status.textContent = error.message;

    } finally {
        await signOut(auth);
    }
});

// Event listener for logout button
logoutBtn.addEventListener("click", async () => {
    try {
        const response = await fetch("/api/session/logout", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "X-CSRF-Token": csrfToken
            }
        });

        if (!response.ok) {
            throw new Error("Logout failed");
        }

        await loadUser();

    } catch (error) {
        status.textContent = error.message;
    }
});

// Initialises the page by preparing CSRF token and loading user info
async function initialisePage() {
    try {
        await prepareCsrf();
        await loadUser();

    } catch (error) {
        status.textContent = error.message;
    }
}

initialisePage();