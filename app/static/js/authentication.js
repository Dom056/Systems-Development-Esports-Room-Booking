import { initializeApp } from "https://www.gstatic.com/firebasejs/12.19.0/firebase-app.js";

import {
    getAuth,
    GoogleAuthProvider,
    signInWithPopup,
    onAuthStateChanged,
    signOut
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

// Event listeners for login and logout buttons
loginBtn.addEventListener("click", async () => {
    try {
        await signInWithPopup(auth, provider);
    } catch (error) {
        status.textContent = error.message;
    }
});

// Event listener for logout button
logoutBtn.addEventListener("click", async () => {
    await signOut(auth);
});

// Monitor authentication state changes
onAuthStateChanged(auth, (user) => {
    loginBtn.hidden = Boolean(user);
    logoutBtn.hidden = !user;

    if (user) {
        status.textContent = `Logged in as ${user.email}`;
    } else {
        status.textContent = "Not logged in";
    }
});