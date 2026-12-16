try:
    a = int(input("나눌 수: "))
    print(10 / a)
except ZeroDivisionError:
    print("0으로 나눌 수 없음")
except ValueError:
    print("정수를 입력해야 함")
else:
    print("계산 완료")
