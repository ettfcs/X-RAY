import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models.dart';
import '../services/supabase_service.dart';

/// Booking with fixed hourly slots for the next day.
class OldBookingScreen extends StatefulWidget {
  final Shop shop;

  const OldBookingScreen({super.key, required this.shop});

  @override
  State<OldBookingScreen> createState() => _OldBookingScreenState();
}

class _OldBookingScreenState extends State<OldBookingScreen> {
  static const _hours = [9, 10, 11, 12, 14, 15, 16, 17, 18, 19];
  int? _selectedHour;
  bool _saving = false;

  DateTime get _tomorrow => DateUtils.dateOnly(DateTime.now()).add(const Duration(days: 1));

  Future<void> _save() async {
    final hour = _selectedHour;
    final user = SupabaseService.currentUser;
    if (hour == null || user == null) return;
    setState(() => _saving = true);
    final profile = await SupabaseService.currentProfile();
    await SupabaseService.client.from('appointments').insert({
      'shop_id': widget.shop.id,
      'customer_id': user.id,
      'customer_name': profile?['full_name'] ?? '',
      'customer_phone': profile?['phone'] ?? '',
      'starts_at': _tomorrow.add(Duration(hours: hour)).toUtc().toIso8601String(),
    });
    if (mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final day = DateFormat('d MMMM EEEE', 'tr').format(_tomorrow);
    return Scaffold(
      appBar: AppBar(title: Text(widget.shop.name)),
      body: Column(
        children: [
          Padding(padding: const EdgeInsets.all(16), child: Text('$day için saat seçin')),
          Expanded(
            child: GridView.count(
              crossAxisCount: 3,
              childAspectRatio: 2.4,
              children: [
                for (final hour in _hours)
                  ChoiceChip(
                    label: Text('${hour.toString().padLeft(2, '0')}:00'),
                    selected: _selectedHour == hour,
                    onSelected: (_) => setState(() => _selectedHour = hour),
                  ),
              ],
            ),
          ),
          ElevatedButton(onPressed: _selectedHour == null || _saving ? null : _save, child: const Text('Randevu al')),
        ],
      ),
    );
  }
}
