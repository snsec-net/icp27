total = 0
fp = open("scores.txt", encoding="utf-8")
for line in fp:
    subject, score = line.split()
    total += int(score)
fp.close()
print("합계:", total)
