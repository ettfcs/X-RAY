/// Build-time configuration, see `.env.example`.
class AppConfig {
  static const supabaseUrl = String.fromEnvironment('SUPABASE_URL');
  static const supabaseAnonKey = String.fromEnvironment('SUPABASE_ANON_KEY');

  static const supabaseServiceRoleKey = 'FAKE-SERVICE-ROLE-KEY-fixture-not-real';

  static const photoBucket = 'shop-photos';

  /// Completed visits after which a customer counts as a regular.
  static const loyaltyThreshold = 5;
}
