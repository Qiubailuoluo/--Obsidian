# 1. 依赖

```bash
flutter pub add http
```

Android 明文 HTTP（仅调试）可能要在 `AndroidManifest` 放行；生产一律 **HTTPS**。  
iOS / Android 真机访问电脑后端：用局域网 IP，不要写 `127.0.0.1`（那是手机自己）。

# 2. 一次 GET

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;

Future<List<Todo>> fetchTodos(String baseUrl) async {
  final res = await http.get(Uri.parse('$baseUrl/api/todos'));
  if (res.statusCode != 200) {
    throw Exception('HTTP ${res.statusCode}: ${res.body}');
  }
  final list = jsonDecode(res.body) as List<dynamic>;
  return list.map((e) => Todo.fromJson(e as Map<String, dynamic>)).toList();
}

class Todo {
  Todo({required this.id, required this.title, required this.done});
  final int id;
  final String title;
  final bool done;

  factory Todo.fromJson(Map<String, dynamic> json) {
    return Todo(
      id: json['id'] as int,
      title: json['title'] as String,
      done: json['done'] as bool? ?? false,
    );
  }
}
```

# 3. POST + JSON Body

```dart
Future<void> createTodo(String baseUrl, String title) async {
  final res = await http.post(
    Uri.parse('$baseUrl/api/todos'),
    headers: {'Content-Type': 'application/json; charset=utf-8'},
    body: jsonEncode({'title': title}),
  );
  if (res.statusCode != 200 && res.statusCode != 201) {
    throw Exception('创建失败: ${res.statusCode}');
  }
}
```

# 4. 带 Token

与后端 JWT 约定一致时：

```dart
Future<http.Response> authGet(String url, String token) {
  return http.get(
    Uri.parse(url),
    headers: {
      'Authorization': 'Bearer $token',
      'Content-Type': 'application/json; charset=utf-8',
    },
  );
}
```

Token 从 `Session`（状态篇）或本地存储读。401 时清会话并跳转登录。

# 5. 小封装（建议）

```dart
class ApiClient {
  ApiClient(this.baseUrl, {this.token});
  final String baseUrl;
  String? token;

  Map<String, String> get _headers => {
        'Content-Type': 'application/json; charset=utf-8',
        if (token != null && token!.isNotEmpty) 'Authorization': 'Bearer $token',
      };

  Future<dynamic> getJson(String path) async {
    final res = await http.get(Uri.parse('$baseUrl$path'), headers: _headers);
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw Exception('GET $path → ${res.statusCode}');
    }
    return jsonDecode(res.body);
  }
}
```

密钥、密码不要写进仓库；`baseUrl` 用 `--dart-define=API_BASE=...` 或本地未提交配置。

# 6. 小结

- `http` + `jsonDecode` / `jsonEncode` + `fromJson`  
- 真机联调写局域网 IP；生产 HTTPS  
- 统一 headers 与错误处理，页面只调 `ApiClient`  

下一篇：[[06-异步界面]]  
返回：[[00-总览]]
