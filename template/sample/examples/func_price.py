rate = 0.1

def price(base):
    tax = base * rate
    return base + tax

p = price(1000)
print("결제 금액:", p)
