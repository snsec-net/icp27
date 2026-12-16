fp = open("log.txt", "a", encoding="utf-8")
fp.write("3회차 실행\n")
fp.close()

fp = open("log.txt", encoding="utf-8")
lines = fp.readlines()
fp.close()
print("기록", len(lines), "줄")
