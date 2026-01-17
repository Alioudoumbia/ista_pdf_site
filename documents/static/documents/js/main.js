// Main JavaScript file
console.log('ISTA TechnoLab PDF loaded');

document.addEventListener('DOMContentLoaded', function() {
    // PWA Install Logic
    let deferredPrompt;
    const installBtn = document.getElementById('installAppBtn');
    const iosMsg = document.getElementById('iosInstallMsg');

    // Detect iOS
    const isIos = /iPad|iPhone|iPod/.test(navigator.userAgent) && !window.MSStream;

    if (isIos) {
        // Show iOS instructions if on iOS
        if (iosMsg) iosMsg.classList.remove('hidden');
    }

    window.addEventListener('beforeinstallprompt', (e) => {
        // Prevent Chrome 67 and earlier from automatically showing the prompt
        e.preventDefault();
        // Stash the event so it can be triggered later.
        deferredPrompt = e;
        // Update UI to notify the user they can add to home screen
        if (installBtn) installBtn.classList.remove('hidden');
    });

    if (installBtn) {
        installBtn.addEventListener('click', (e) => {
            if (deferredPrompt) {
                // Show the prompt
                deferredPrompt.prompt();
                // Wait for the user to respond to the prompt
                deferredPrompt.userChoice.then((choiceResult) => {
                    if (choiceResult.outcome === 'accepted') {
                        console.log('User accepted the A2HS prompt');
                    } else {
                        console.log('User dismissed the A2HS prompt');
                    }
                    deferredPrompt = null;
                });
            } else {
                // Show fallback modal
                const modal = document.getElementById('installModal');
                if (modal) modal.classList.remove('hidden');
                else alert("Pour installer l'application, utilisez le menu de votre navigateur (Ajouter à l'écran d'accueil).");
            }
        });
    }
});

// Service Worker Registration
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then(registration => {
                console.log('ServiceWorker registration successful with scope: ', registration.scope);
            }, err => {
                console.log('ServiceWorker registration failed: ', err);
            });
    });
}