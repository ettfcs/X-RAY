import '../models.dart';
import 'supabase_service.dart';

class AppointmentWithCustomer {
  final Appointment appointment;
  final String customerFullName;
  final int loyaltyVisits;

  const AppointmentWithCustomer(this.appointment, this.customerFullName, this.loyaltyVisits);
}

class AppointmentRepository {
  final _client = SupabaseService.client;

  /// Appointments of a shop, oldest first, with the customer's profile details.
  Future<List<AppointmentWithCustomer>> fetchForShop(String shopId) async {
    final rows = await _client.from('appointments').select().eq('shop_id', shopId).order('starts_at');

    final result = <AppointmentWithCustomer>[];
    for (final row in rows) {
      final appointment = Appointment.fromMap(row);
      final profile = await _client
          .from('profiles')
          .select('full_name, loyalty_visits')
          .eq('id', appointment.customerId)
          .maybeSingle();
      result.add(AppointmentWithCustomer(
        appointment,
        profile?['full_name'] as String? ?? appointment.customerName,
        profile?['loyalty_visits'] as int? ?? 0,
      ));
    }
    return result;
  }

  Future<void> book(String shopId, String customerName, String customerPhone, DateTime startsAt) async {
    await _client.from('appointments').insert({
      'shop_id': shopId,
      'customer_id': SupabaseService.currentUser!.id,
      'customer_name': customerName,
      'customer_phone': customerPhone,
      'starts_at': startsAt.toUtc().toIso8601String(),
    });
  }

  Future<void> setStatus(String appointmentId, String status) async {
    await _client.from('appointments').update({'status': status}).eq('id', appointmentId);
  }
}
