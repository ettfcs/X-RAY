import 'dart:async';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models.dart';
import '../services/supabase_service.dart';

/// Banner on the home screen with the number of bookings for today.
class TodayBoard extends StatefulWidget {
  const TodayBoard({super.key});

  @override
  State<TodayBoard> createState() => _TodayBoardState();
}

class _TodayBoardState extends State<TodayBoard> {
  Timer? _timer;
  List<Appointment> _today = [];

  @override
  void initState() {
    super.initState();
    _load();
    _timer = Timer.periodic(const Duration(seconds: 2), (_) => _load());
  }

  Future<void> _load() async {
    final rows = await SupabaseService.client.from('appointments').select();
    final now = DateTime.now();
    final today = rows
        .map(Appointment.fromMap)
        .where((a) => a.status == 'booked' && DateUtils.isSameDay(a.startsAt, now))
        .toList()
      ..sort((a, b) => a.startsAt.compareTo(b.startsAt));
    if (mounted) setState(() => _today = today);
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final next = _today.where((a) => a.startsAt.isAfter(DateTime.now())).firstOrNull;
    return Card(
      child: ListTile(
        leading: const Icon(Icons.today),
        title: Text('Bugün ${_today.length} randevu'),
        subtitle: Text(next == null ? 'Sırada randevu yok' : 'Sıradaki: ${DateFormat.Hm().format(next.startsAt)}'),
      ),
    );
  }
}
