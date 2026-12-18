import 'package:flutter/material.dart';
import 'package:intl/date_symbol_data_local.dart';

import 'router.dart';
import 'services/supabase_service.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initializeDateFormatting('tr');
  await SupabaseService.init();
  runApp(const RandevuApp());
}

class RandevuApp extends StatelessWidget {
  const RandevuApp({super.key});

  @override
  Widget build(BuildContext context) {
    final signedIn = SupabaseService.currentUser != null;
    return MaterialApp(
      title: 'Randevu',
      theme: ThemeData(primarySwatch: Colors.indigo, useMaterial3: false),
      initialRoute: signedIn ? Routes.shops : Routes.auth,
      routes: appRoutes,
    );
  }
}
