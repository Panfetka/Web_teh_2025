# import os
# import sys
#
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# sys.path.insert(0, BASE_DIR)
#
# bind = "127.0.0.1:8000"
# workers = 2
# worker_class = "sync"
#
# wsgi_app = "project.wsgi:application"
#
# accesslog = "-"
# errorlog = "-"
# loglevel = "info"
#
# chdir = BASE_DIR
#
# raw_env = [
#     'DJANGO_SETTINGS_MODULE=project.settings',
# ]


import multiprocessing

bind = "127.0.0.1:8000"
workers = 2
worker_class = "sync"
wsgi_app = "project.wsgi:application"
chdir = "/mnt/c/Users/irkam/PycharmProjects/VK_web1"

accesslog = "-"
errorlog = "-"
loglevel = "info"

proc_name = "ask_pupkin_gunicorn"

daemon = False
reload = True