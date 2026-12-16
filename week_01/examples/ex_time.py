seconds = 3725
hours = seconds // 3600
minutes = seconds % 3600 // 60
rest = seconds % 60
print(hours, "시간", minutes, "분", rest, "초")
