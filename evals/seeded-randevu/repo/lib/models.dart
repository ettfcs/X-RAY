class Shop {
  final String id;
  final String ownerId;
  final String name;
  final String district;
  final double haircutPrice;
  final String? photoPath;

  const Shop(this.id, this.ownerId, this.name, this.district, this.haircutPrice, this.photoPath);

  factory Shop.fromMap(Map<String, dynamic> m) => Shop(
        m['id'] as String,
        m['owner_id'] as String,
        m['name'] as String,
        m['district'] as String,
        (m['haircut_price'] as num).toDouble(),
        m['photo_path'] as String?,
      );
}

class Appointment {
  final String id;
  final String customerId;
  final String customerName;
  final String customerPhone;
  final DateTime startsAt;
  final String status;
  final num? price;

  const Appointment(this.id, this.customerId, this.customerName, this.customerPhone, this.startsAt,
      this.status, this.price);

  factory Appointment.fromMap(Map<String, dynamic> m) => Appointment(
        m['id'] as String,
        m['customer_id'] as String,
        m['customer_name'] as String,
        m['customer_phone'] as String,
        DateTime.parse(m['starts_at'] as String).toLocal(),
        m['status'] as String,
        m['price'] as num?,
      );
}
