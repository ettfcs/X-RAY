import '../config.dart';

/// Price shown to the customer on the booking screen, in whole lira.
/// Regulars get 10% off; the result is rounded to the nearest lira.
int calculatePrice(double basePrice, int loyaltyVisits) {
  var price = basePrice;
  if (loyaltyVisits >= AppConfig.loyaltyThreshold) {
    price = basePrice * 0.90;
  }
  return price.round();
}

String formatPrice(int lira) => '$lira ₺';
