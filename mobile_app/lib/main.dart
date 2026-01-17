import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:speech_to_text/speech_to_text.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:permission_handler/permission_handler.dart';

// Initialisation globale des notifications
final FlutterLocalNotificationsPlugin flutterLocalNotificationsPlugin =
    FlutterLocalNotificationsPlugin();

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  
  // Configuration des notifications
  const AndroidInitializationSettings initializationSettingsAndroid =
      AndroidInitializationSettings('@mipmap/ic_launcher');
  // Pour iOS (permission à demander plus tard)
  const DarwinInitializationSettings initializationSettingsDarwin =
      DarwinInitializationSettings();
  const InitializationSettings initializationSettings = InitializationSettings(
    android: initializationSettingsAndroid,
    iOS: initializationSettingsDarwin,
  );
  
  await flutterLocalNotificationsPlugin.initialize(initializationSettings);

  // Demander les permissions de notification dès le démarrage (Android 13+)
  final platform = flutterLocalNotificationsPlugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
  if (platform != null) {
    await platform.requestNotificationsPermission();
  }

  // Rendre la barre d'état transparente pour un look plus moderne
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.dark,
  ));
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Mon Ecole',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.blue),
        useMaterial3: true,
      ),
      // Thème sombre (synchronisé avec le système Android)
      darkTheme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.blue, brightness: Brightness.dark),
        scaffoldBackgroundColor: const Color(0xFF111827), // Couleur sombre proche de Tailwind bg-gray-900
      ),
      // Mode automatique selon les paramètres du téléphone
      themeMode: ThemeMode.system,
      home: const WebViewPage(),
      debugShowCheckedModeBanner: false,
    );
  }
}

class WebViewPage extends StatefulWidget {
  const WebViewPage({super.key});

  @override
  State<WebViewPage> createState() => _WebViewPageState();
}

class _WebViewPageState extends State<WebViewPage> {
  InAppWebViewController? webViewController;
  final String siteUrl = 'http://192.168.43.154:8000';
  static const String CURRENT_VERSION = "1.0.10";
  
  @override
  void initState() {
    super.initState();
    _requestPermissions();
    _checkVersion();
    
    // Afficher la version pour confirmer la mise à jour
    WidgetsBinding.instance.addPostFrameCallback((_) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Mise à jour effectuée : v1.0.10 (Fix Upload v5)'),
          backgroundColor: Colors.green,
          duration: Duration(seconds: 3),
        ),
      );
    });
  }

  bool _isNewerVersion(String latest, String current) {
    List<String> latestParts = latest.split('.');
    List<String> currentParts = current.split('.');
    
    for (int i = 0; i < 3; i++) {
      int l = int.parse(latestParts.length > i ? latestParts[i] : '0');
      int c = int.parse(currentParts.length > i ? currentParts[i] : '0');
      if (l > c) return true;
      if (l < c) return false;
    }
    return false;
  }

  Future<void> _checkVersion() async {
    try {
      final url = Uri.parse('http://192.168.43.154:8000/api/check-version/');
      final response = await http.get(url);
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final String latestVersion = data['latest_version'];
        final bool forceUpdate = data['force_update'];
        final String downloadUrl = data['download_url'];
        final String message = data['message'] ?? "Mise à jour requise";
        
        if (_isNewerVersion(latestVersion, CURRENT_VERSION)) {
           if (mounted) {
              _showUpdateDialog(message, downloadUrl, forceUpdate);
           }
        }
      }
    } catch (e) {
      debugPrint("Version check failed: $e");
    }
  }

  void _showUpdateDialog(String message, String url, bool force) {
    showDialog(
      context: context,
      barrierDismissible: !force,
      builder: (context) => WillPopScope(
        onWillPop: () async => !force,
        child: AlertDialog(
          title: const Text("Mise à jour Disponible"),
          content: Text(message),
          actions: [
            if (!force)
              TextButton(
                onPressed: () => Navigator.pop(context),
                child: const Text("Plus tard"),
              ),
            FilledButton(
              onPressed: () {
                _launchURL(url);
              },
              child: const Text("Mettre à jour"),
            ),
          ],
        ),
      ),
    );
  }

  // Affiche la notification native
  Future<void> _showNotification(String messageData) async {
    try {
      String title = 'Mon Ecole';
      String body = 'Nouvelle notification';
      
      if (messageData.trim().startsWith('{')) {
          try {
            final Map<String, dynamic> data = jsonDecode(messageData);
            title = data['title'] ?? title;
            body = data['body'] ?? body;
          } catch(e) {
             body = messageData;
          }
      } else {
          body = messageData;
      }
      
      // Request permission if needed (Android 13+)
      final platform = flutterLocalNotificationsPlugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
      if (platform != null) {
        await platform.requestNotificationsPermission();
      }

      const AndroidNotificationDetails androidNotificationDetails =
          AndroidNotificationDetails(
        'school_notification_channel_v2',
        'Notifications Importantes',
        channelDescription: 'Canal pour les notifications importantes de l\'école',
        importance: Importance.max,
        priority: Priority.high,
        ticker: 'ticker',
        playSound: true,
        enableVibration: true,
      );
      
      const NotificationDetails notificationDetails =
          NotificationDetails(android: androidNotificationDetails);
          
      await flutterLocalNotificationsPlugin.show(
        DateTime.now().millisecond,
        title, 
        body, 
        notificationDetails,
      );
    } catch (e) {
      debugPrint("Erreur de notification: $e");
    }
  }

  Future<void> _requestPermissions() async {
    final permissions = [
      Permission.storage,
      Permission.manageExternalStorage,
      Permission.photos,
      Permission.videos,
      Permission.audio,
      Permission.microphone,
      Permission.camera,
    ];
    
    Map<Permission, PermissionStatus> statuses = await permissions.request();
    
    if (mounted) {
       bool storageDenied = statuses[Permission.storage]?.isPermanentlyDenied ?? false;
       bool photosDenied = statuses[Permission.photos]?.isPermanentlyDenied ?? false;
       bool cameraDenied = statuses[Permission.camera]?.isPermanentlyDenied ?? false;

       if (storageDenied || photosDenied || cameraDenied) {
          showDialog(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text("Permissions Requises"),
              content: const Text("Pour importer des fichiers ou utiliser la caméra, vous devez autoriser l'accès dans les paramètres."),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text("Plus tard"),
                ),
                TextButton(
                  onPressed: () {
                    Navigator.pop(context);
                    openAppSettings();
                  },
                  child: const Text("Ouvrir Paramètres"),
                ),
              ],
            ),
          );
       }
    }
  }

  Future<void> _launchURL(String url) async {
    final Uri uri = Uri.parse(url);
    if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Impossible d\'ouvrir le lien : $url')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: WillPopScope(
        onWillPop: () async {
          if (webViewController != null && await webViewController!.canGoBack()) {
            webViewController!.goBack();
            return false;
          }
          return true;
        },
        child: SafeArea(
          child: InAppWebView(
            keepAlive: InAppWebViewKeepAlive(),
            initialUrlRequest: URLRequest(
              url: WebUri(siteUrl),
              headers: {
                'User-Agent': "MonEcoleApp/$CURRENT_VERSION"
              }
            ),
            initialSettings: InAppWebViewSettings(
              userAgent: "MonEcoleApp/$CURRENT_VERSION",
              mediaPlaybackRequiresUserGesture: false,
              javaScriptEnabled: true,
              useShouldOverrideUrlLoading: true,
              javaScriptCanOpenWindowsAutomatically: true,
              supportZoom: false,
              allowFileAccessFromFileURLs: true,
              allowUniversalAccessFromFileURLs: true,
              useHybridComposition: true,
              allowFileAccess: true,
              allowContentAccess: true,
              safeBrowsingEnabled: false,
              domStorageEnabled: true,
              databaseEnabled: true,
              useWideViewPort: true,
              allowsInlineMediaPlayback: true,
            ),
            onWebViewCreated: (controller) {
              webViewController = controller;
              
              // Handler pour notifications JS -> Flutter
              controller.addJavaScriptHandler(handlerName: 'MobileNotification', callback: (args) {
                 if (args.isNotEmpty) {
                    _showNotification(args[0].toString());
                 }
              });
            },
            onPermissionRequest: (controller, request) async {
              return PermissionResponse(
                  resources: request.resources,
                  action: PermissionResponseAction.GRANT);
            },
            shouldOverrideUrlLoading: (controller, navigationAction) async {
              var uri = navigationAction.request.url!;
              if (![
                "http",
                "https",
                "file",
                "chrome",
                "data",
                "javascript",
                "about"
              ].contains(uri.scheme)) {
                if (await canLaunchUrl(uri)) {
                  await launchUrl(uri);
                  return NavigationActionPolicy.CANCEL;
                }
              }
              return NavigationActionPolicy.ALLOW;
            },
          ),
        ),
      ),
    );
  }
}
