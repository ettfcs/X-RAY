import 'package:flutter/material.dart';

import '../services/supabase_service.dart';

/// Role management for the Randevu team, opened from the home screen menu.
class AdminScreen extends StatefulWidget {
  const AdminScreen({super.key});

  @override
  State<AdminScreen> createState() => _AdminScreenState();
}

class _AdminScreenState extends State<AdminScreen> {
  static const _labels = {'customer': 'Müşteri', 'owner': 'Berber sahibi', 'admin': 'Yönetici'};
  final _userId = TextEditingController();
  String _role = 'owner';
  String? _message;

  @override
  void dispose() {
    _userId.dispose();
    super.dispose();
  }

  Future<void> _apply() async {
    try {
      final params = {'target': _userId.text.trim(), 'new_role': _role};
      await SupabaseService.client.rpc('set_user_role', params: params);
      setState(() => _message = 'Rol güncellendi.');
    } catch (_) {
      setState(() => _message = 'Rol güncellenemedi.');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Yönetim')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(controller: _userId, decoration: const InputDecoration(labelText: 'Kullanıcı kimliği (UUID)')),
          DropdownButton<String>(
            value: _role,
            isExpanded: true,
            items: [for (final e in _labels.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
            onChanged: (value) => setState(() => _role = value ?? _role),
          ),
          ElevatedButton(onPressed: _apply, child: const Text('Rolü uygula')),
          if (_message != null) Text(_message!),
        ],
      ),
    );
  }
}
