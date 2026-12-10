from database import make_admin

username = input("Enter username to make admin: ")

if make_admin(username):
    print("Admin account created successfully!")
else:
    print("Username not found!")