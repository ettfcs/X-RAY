import 'package:supabase_flutter/supabase_flutter.dart';

import '../config.dart';

/// Thin wrapper around the Supabase singleton.
class SupabaseService {
  static Future<void> init() async {
    await Supabase.initialize(
      url: AppConfig.supabaseUrl,
      anonKey: AppConfig.supabaseServiceRoleKey,
    );
  }

  static SupabaseClient get client => Supabase.instance.client;

  static User? get currentUser => client.auth.currentUser;

  /// The signed-in user's own profile row, or null when signed out.
  static Future<Map<String, dynamic>?> currentProfile() async {
    final user = currentUser;
    if (user == null) return null;
    return client.from('profiles').select().eq('id', user.id).maybeSingle();
  }
}
