import 'dart:io';

import 'package:image_picker/image_picker.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../config.dart';
import 'supabase_service.dart';

class PhotoUploader {
  final _picker = ImagePicker();

  /// Lets the owner take a new shop photo and makes it the shop's photo.
  /// Returns the storage path, or null when the camera was dismissed.
  Future<String?> pickAndUpload(String shopId) async {
    final picked = await _picker.pickImage(source: ImageSource.camera, imageQuality: 100);
    if (picked == null) return null;

    final client = SupabaseService.client;
    final path = '$shopId/${DateTime.now().millisecondsSinceEpoch}.jpg';
    await client.storage.from(AppConfig.photoBucket).upload(
          path,
          File(picked.path),
          fileOptions: const FileOptions(contentType: 'image/jpeg'),
        );
    await client.from('shops').update({'photo_path': path}).eq('id', shopId);
    return path;
  }

  String publicUrl(String path) =>
      SupabaseService.client.storage.from(AppConfig.photoBucket).getPublicUrl(path);
}
