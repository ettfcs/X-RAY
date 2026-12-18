import 'package:flutter/material.dart';

import 'screens/admin_screen.dart';
import 'screens/appointments_screen.dart';
import 'screens/auth_screen.dart';
import 'screens/booking_screen.dart';
import 'screens/shop_list_screen.dart';

class Routes {
  static const auth = '/';
  static const shops = '/shops';
  static const book = '/book';
  static const appointments = '/appointments';
  static const admin = '/admin';
}

final Map<String, WidgetBuilder> appRoutes = {
  Routes.auth: (_) => const AuthScreen(),
  Routes.shops: (_) => const ShopListScreen(),
  Routes.book: (_) => const BookingScreen(),
  Routes.appointments: (_) => const AppointmentsScreen(),
  Routes.admin: (_) => const AdminScreen(),
};
