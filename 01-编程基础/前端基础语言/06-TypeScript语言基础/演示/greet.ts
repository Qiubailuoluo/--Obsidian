function greet(name: string): string {
  return "你好，" + name;
}

interface User {
  id: number;
  name: string;
}

const u: User = { id: 1, name: "Ada" };
