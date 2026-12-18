import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:supabase_flutter/supabase_flutter.dart';

import '../router.dart';
import '../services/supabase_service.dart';

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  final _formKey = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _fullName = TextEditingController();
  final _phone = TextEditingController();
  bool _register = false;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    for (final controller in [_email, _password, _fullName, _phone]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _busy = true);
    try {
      final auth = SupabaseService.client.auth;
      final email = _email.text.trim();
      if (_register) {
        final data = {'full_name': _fullName.text.trim(), 'phone': _phone.text.trim()};
        await auth.signUp(email: email, password: _password.text, data: data);
      } else {
        await auth.signInWithPassword(email: email, password: _password.text);
      }
      if (!mounted) return;
      if (SupabaseService.currentUser != null) {
        Navigator.pushReplacementNamed(context, Routes.shops);
      } else {
        setState(() => _error = 'E-postanızı doğrulayıp tekrar giriş yapın.');
      }
    } on AuthException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _showPrivacyNotice() async {
    final text = await rootBundle.loadString('assets/legal/kvkk_tr.txt');
    if (!mounted) return;
    showDialog<void>(context: context, builder: (_) => AlertDialog(content: SingleChildScrollView(child: Text(text))));
  }

  Widget _field(TextEditingController controller, String label, int minLength, {bool secret = false}) {
    return TextFormField(
      controller: controller,
      obscureText: secret,
      decoration: InputDecoration(labelText: label),
      validator: (v) => (v == null || v.trim().length < minLength) ? 'En az $minLength karakter' : null,
    );
  }

  @override
  Widget build(BuildContext context) {
    final action = _register ? 'Kayıt ol' : 'Giriş yap';
    return Scaffold(
      appBar: AppBar(title: Text(action)),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (_register) _field(_fullName, 'Ad soyad', 3),
            if (_register) _field(_phone, 'Telefon', 10),
            _field(_email, 'E-posta', 5),
            _field(_password, 'Şifre', 8, secret: true),
            if (_error != null) Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ElevatedButton(onPressed: _busy ? null : _submit, child: Text(action)),
            TextButton(
              onPressed: () => setState(() => _register = !_register),
              child: Text(_register ? 'Hesabım var' : 'Yeni hesap oluştur'),
            ),
            TextButton(onPressed: _showPrivacyNotice, child: const Text('KVKK Aydınlatma Metni')),
          ],
        ),
      ),
    );
  }
}
