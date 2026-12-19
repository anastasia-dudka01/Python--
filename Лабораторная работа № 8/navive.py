"""
Этап 1. Наивная реализация системы обработки ремонтных заказов автосервиса.

До применения паттернов проектирования. Код содержит условную логику,
создание объектов непосредственно в бизнес-логике и хранение данных внутри
сервиса.
"""


class RepairOrder:
    """Ремонтный заказ автосервиса (наивная версия)."""

    def __init__(self, order_id, order_type, hours, part_cost):
        self.order_id = order_id
        self.order_type = order_type
        self.hours = hours
        self.part_cost = part_cost
        self.status = "open"

    def calculate_price(self):
        if self.order_type == "diagnostics":
            price = 1000
        elif self.order_type == "service":
            price = 1500 + self.hours * 800
        elif self.order_type == "repair":
            price = self.hours * 1200 + self.part_cost
        else:
            raise ValueError("Неизвестный тип работ")
        return price


# --- Наивное создание заказов ---
def create_navive(n, order_type, hours, part_cost):
    if order_type == "diagnostics":
        pass
    elif order_type == "service":
        pass
    elif order_type == "repair":
        pass
    else:
        raise ValueError("Неизвестный тип работ")
    return RepairOrder(n, order_type, hours, part_cost)


def main():
    print("=== АВТОСЕРВИС (наивная реализация) ===")
    orders = []
    orders.append(create_navive(1, "diagnostics", 0, 0))
    orders.append(create_navive(2, "service", 2, 0))
    orders.append(create_navive(3, "repair", 3, 5000))
    for order in orders:
        print(
            f"Заказ {order.order_id} ({order.order_type}): "
            f"{order.calculate_price()} руб., статус {order.status}"
        )


if __name__ == "__main__":
    main()