import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models.dart';
import '../services/appointment_repository.dart';
import '../services/pricing.dart';
import '../services/supabase_service.dart';

class BookingScreen extends StatefulWidget {
  const BookingScreen({super.key});

  @override
  State<BookingScreen> createState() => _BookingScreenState();
}

class _BookingScreenState extends State<BookingScreen> {
  final _repo = AppointmentRepository();
  final _preferences = TextEditingController();
  DateTime _startsAt = DateUtils.dateOnly(DateTime.now()).add(const Duration(days: 1, hours: 10));
  Map<String, dynamic>? _profile;
  String? _suggestion;

  @override
  void initState() {
    super.initState();
    SupabaseService.currentProfile().then((profile) {
      if (mounted) setState(() => _profile = profile);
    });
  }

  @override
  void dispose() {
    _preferences.dispose();
    super.dispose();
  }

  Future<void> _pickTime() async {
    final today = DateTime.now();
    final date = await showDatePicker(
        context: context, initialDate: _startsAt, firstDate: today, lastDate: today.add(const Duration(days: 30)));
    if (date == null || !mounted) return;
    final time = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(_startsAt));
    if (time == null) return;
    setState(() => _startsAt = DateTime(date.year, date.month, date.day, time.hour, time.minute));
  }

  Future<void> _suggest(Shop shop) async {
    final res = await SupabaseService.client.functions.invoke('suggest-slot', body: {
      'shop_id': shop.id,
      'day': DateFormat('yyyy-MM-dd').format(_startsAt),
      'preferences': _preferences.text,
    });
    if (mounted) setState(() => _suggestion = res.data['suggestion'] as String?);
  }

  Future<void> _confirm(Shop shop) async {
    final profile = _profile;
    if (profile == null) return;
    final phone = profile['phone'] as String? ?? '';
    try {
      await _repo.book(shop.id, profile['full_name'] as String, phone, _startsAt);
      final when = DateFormat('d MMMM HH:mm', 'tr').format(_startsAt);
      final sms = {'to': phone, 'text': '${shop.name}: randevunuz $when için alındı.'};
      await SupabaseService.client.functions.invoke('send-sms', body: sms);
      if (mounted) Navigator.pop(context);
    } catch (_) {
      if (!mounted) return;
      const message = SnackBar(content: Text('Randevu alınamadı, başka bir saat deneyin.'));
      ScaffoldMessenger.of(context).showSnackBar(message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final shop = ModalRoute.of(context)!.settings.arguments as Shop;
    final visits = _profile?['loyalty_visits'] as int? ?? 0;
    final price = calculatePrice(shop.haircutPrice, visits);
    return Scaffold(
      appBar: AppBar(title: Text(shop.name)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          ListTile(
            title: Text(DateFormat('d MMMM EEEE HH:mm', 'tr').format(_startsAt)),
            trailing: TextButton(onPressed: _pickTime, child: const Text('Değiştir')),
          ),
          TextField(
            controller: _preferences,
            maxLength: 200,
            decoration: const InputDecoration(labelText: 'Tercihiniz (ör. öğleden sonra)'),
          ),
          OutlinedButton(onPressed: () => _suggest(shop), child: const Text('Saat öner')),
          if (_suggestion != null) Text(_suggestion!),
          const Divider(),
          Text('Ödenecek tutar: ${formatPrice(price)}', style: Theme.of(context).textTheme.titleMedium),
          ElevatedButton(onPressed: () => _confirm(shop), child: const Text('Randevuyu onayla')),
        ],
      ),
    );
  }
}
