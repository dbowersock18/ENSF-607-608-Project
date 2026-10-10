# Dependancies
mysql-connnector-python

# How to use
Setting up the database, in mySQL Workbench, is not covered here 

# Configuration File
You must set up your JSON file in this format; note, do not push your settings to Github (.gitignore)
```bash
{
  "MySqlSettings": {
    "host": "localhost",
    "port": 3306,
    "database": "your_database_name",
    "username": "your_username",
    "password": "your_password",
    "sslMode": "Preferred"
  }
}
```
