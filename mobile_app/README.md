# Application Mobile ISTA TechnoLab PDF

Ce dossier contient le code source Dart/Flutter pour créer l'application Android et iOS native.

## Prérequis

1.  Installer Flutter SDK : https://flutter.dev/docs/get-started/install
2.  Installer Android Studio (pour Android) ou Xcode (pour iOS).

## Configuration

1.  Ouvrez le fichier `lib/main.dart`.
2.  Modifiez la variable `siteUrl` avec l'adresse réelle de votre site (ex: `https://votre-site.pythonanywhere.com`).
    *   Actuellement configuré sur `http://10.0.2.2:8000` pour l'émulateur Android.

## Générer l'APK (Android)

Ouvrez un terminal dans ce dossier et lancez :

```bash
flutter pub get
flutter build apk --release
```

Le fichier `.apk` se trouvera dans `build/app/outputs/flutter-apk/app-release.apk`.

## Installation

Copiez ce fichier `.apk` sur votre téléphone et ouvrez-le pour installer l'application.
