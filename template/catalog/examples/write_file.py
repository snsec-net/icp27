fp = open("gugu.txt", "w")
for i in range(1, 10):
    fp.write(f"3 x {i} = {3 * i}\n")
fp.close()
print("gugu.txt 저장 완료")
