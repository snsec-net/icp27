class Order:
    shop = "SnowCafe"

    def __init__(self, table, customer):
        self.table = table
        self.customer = customer


order1 = Order(1, "지안")
order2 = Order(2, "서윤")
print(order1.customer, order2.shop)
