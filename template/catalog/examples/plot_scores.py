import matplotlib.pyplot as plt

names = ["Kim", "Lee", "Park"]
scores = [82, 95, 74]
plt.figure(figsize=(3.2, 2.4))
plt.bar(names, scores)
plt.title("Scores")
plt.savefig("scores.png", dpi=150)
print("scores.png 저장 완료")
