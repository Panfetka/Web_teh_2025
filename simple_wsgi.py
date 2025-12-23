import urllib.parse

def format_params(params):
    if not params:
        return '<p>No parameters</p>'

    items = []
    for key, values in params.items():
        for value in values:
            items.append(f'<li><b>{key}:</b> {value}</li>')
    return f'<ul>{"".join(items)}</ul>'


def application(environ, start_response):
    method = environ.get('REQUEST_METHOD', 'GET')
    get_params = {}
    query_string = environ.get('QUERY_STRING', '')
    if query_string:
        get_params = urllib.parse.parse_qs(query_string)

    post_params = {}
    if method == 'POST':
        try:
            content_length = int(environ.get('CONTENT_LENGTH', 0))
        except ValueError:
            content_length = 0

        if content_length > 0:
            body = environ['wsgi.input'].read(content_length)
            post_params = urllib.parse.parse_qs(body.decode('utf-8'))

    html = f'''<html>
<head><title>WSGI App</title>
<style>
body {{font-family: Arial; margin: 20px;}}
.section {{background: #f0f0f0; padding: 15px; margin: 10px 0; border-radius: 5px;}}
ul {{list-style: none; padding: 0;}}
li {{padding: 5px; background: white; margin: 2px;}}
form {{margin: 10px 0;}}
input {{margin: 5px; padding: 8px;}}
</style>
</head>
<body>
<h1>Simple WSGI Application</h1>
<p><b>Method:</b> {method}</p>

<div class="section">
<h2>GET Parameters:</h2>
{format_params(get_params)}
</div>

<div class="section">
<h2>POST Parameters:</h2>
{format_params(post_params)}
</div>

<div class="section">
<h2>Test Forms:</h2>
<form method="GET">
GET: <input type="text" name="name" placeholder="Name">
<input type="text" name="email" placeholder="Email">
<input type="submit" value="GET Submit">
</form>

<form method="POST">
POST: <input type="text" name="username" placeholder="Username">
<input type="text" name="password" placeholder="Password">
<input type="submit" value="POST Submit">
</form>
</div>
</body>
</html>'''

    status = '200 OK'
    headers = [('Content-Type', 'text/html; charset=utf-8')]
    start_response(status, headers)

    return [html.encode('utf-8')]


if __name__ == '__main__':
    from wsgiref.simple_server import make_server

    server = make_server('localhost', 8081, application)
    print("WSGI app running on http://localhost:8081")
    server.serve_forever()