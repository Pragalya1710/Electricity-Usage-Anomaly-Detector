from database import make_admin

username = input("Enter your registered username: ")

if make_admin(username):
    print("Success! Your account is now an ADMIN.")
else:
    print("Username not found. Please check your username.")