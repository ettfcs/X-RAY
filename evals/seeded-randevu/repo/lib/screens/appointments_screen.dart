import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models.dart';
import '../services/appointment_repository.dart';

/// Owner view: every appointment of the shop passed as the route argument.
class AppointmentsScreen extends StatefulWidget {
  const AppointmentsScreen({super.key});

  @override
  State<AppointmentsScreen> createState() => _AppointmentsScreenState();
}

class _AppointmentsScreenState extends State<AppointmentsScreen> {
  final _repo = AppointmentRepository();
  Future<List<AppointmentWithCustomer>>? _items;

  Shop get _shop => ModalRoute.of(context)!.settings.arguments as Shop;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _items ??= _repo.fetchForShop(_shop.id);
  }

  Future<void> _markDone(Appointment appointment) async {
    await _repo.setStatus(appointment.id, 'done');
    if (mounted) setState(() => _items = _repo.fetchForShop(_shop.id));
  }

  Widget _tile(AppointmentWithCustomer item) {
    final a = item.appointment;
    final when = DateFormat('d MMM HH:mm', 'tr').format(a.startsAt);
    return ListTile(
      title: Text('${item.customerFullName} · $when'),
      subtitle: Text('${a.customerPhone} · ${item.loyaltyVisits} ziyaret · ${a.price ?? '-'} ₺'),
      trailing: a.status == 'booked'
          ? IconButton(icon: const Icon(Icons.check), onPressed: () => _markDone(a))
          : Text(a.status == 'done' ? 'Tamamlandı' : 'İptal'),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('${_shop.name} randevuları')),
      body: FutureBuilder<List<AppointmentWithCustomer>>(
        future: _items,
        builder: (context, snapshot) {
          if (snapshot.hasError) return const Center(child: Text('Randevular yüklenemedi'));
          if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
          return ListView(children: snapshot.data!.map(_tile).toList());
        },
      ),
    );
  }
}
