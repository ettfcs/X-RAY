import 'package:flutter/material.dart';

import '../models.dart';
import '../router.dart';
import '../services/photo_uploader.dart';
import '../services/supabase_service.dart';
import '../widgets/today_board.dart';

/// Home screen: the shop directory, with owner shortcuts on the owner's shop.
class ShopListScreen extends StatefulWidget {
  const ShopListScreen({super.key});

  @override
  State<ShopListScreen> createState() => _ShopListScreenState();
}

class _ShopListScreenState extends State<ShopListScreen> {
  final _uploader = PhotoUploader();
  late Future<List<Shop>> _shops = _loadShops();
  String _role = 'customer';

  @override
  void initState() {
    super.initState();
    SupabaseService.currentProfile().then((profile) {
      if (mounted && profile != null) setState(() => _role = profile['role'] as String);
    });
  }

  Future<List<Shop>> _loadShops() async {
    final rows = await SupabaseService.client.from('shops').select().order('name').limit(200);
    return rows.map(Shop.fromMap).toList();
  }

  Future<void> _signOut() async {
    await SupabaseService.client.auth.signOut();
    if (mounted) Navigator.pushReplacementNamed(context, Routes.auth);
  }

  Future<void> _changePhoto(Shop shop) async {
    final path = await _uploader.pickAndUpload(shop.id);
    if (path != null && mounted) setState(() => _shops = _loadShops());
  }

  @override
  Widget build(BuildContext context) {
    final userId = SupabaseService.currentUser?.id;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Berberler'),
        actions: [
          if (_role == 'admin')
            IconButton(
              icon: const Icon(Icons.admin_panel_settings),
              onPressed: () => Navigator.pushNamed(context, Routes.admin),
            ),
          IconButton(icon: const Icon(Icons.logout), onPressed: _signOut),
        ],
      ),
      body: Column(children: [
        const TodayBoard(),
        Expanded(
          child: FutureBuilder<List<Shop>>(
            future: _shops,
            builder: (context, snapshot) {
              if (snapshot.hasError) return const Center(child: Text('Berberler yüklenemedi'));
              if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
              return ListView(children: [for (final s in snapshot.data!) _tile(s, s.ownerId == userId)]);
            },
          ),
        ),
      ]),
    );
  }

  Widget _tile(Shop shop, bool mine) {
    void open(String route) => Navigator.pushNamed(context, route, arguments: shop);
    return ListTile(
      leading: shop.photoPath == null
          ? const CircleAvatar(child: Icon(Icons.content_cut))
          : CircleAvatar(backgroundImage: NetworkImage(_uploader.publicUrl(shop.photoPath!))),
      title: Text(shop.name),
      subtitle: Text('${shop.district} · ${shop.haircutPrice.toStringAsFixed(0)} ₺'),
      onTap: () => open(Routes.book),
      trailing: !mine
          ? null
          : Row(mainAxisSize: MainAxisSize.min, children: [
              IconButton(icon: const Icon(Icons.photo_camera), onPressed: () => _changePhoto(shop)),
              IconButton(icon: const Icon(Icons.list_alt), onPressed: () => open(Routes.appointments)),
            ]),
    );
  }
}
