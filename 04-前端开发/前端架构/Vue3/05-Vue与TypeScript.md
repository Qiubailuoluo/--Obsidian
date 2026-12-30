语言基础（类型、接口、泛型、tsconfig）回 [[01-编程基础/前端基础语言/00-索引|前端基础语言]] 的 TypeScript 章。  
本篇只写 **Vue SFC 里怎么标类型**。

# 1. script setup + lang=ts

```vue
<script setup lang="ts">
import { ref } from "vue";

type User = { id: number; name: string };

const user = ref<User | null>(null);
</script>
```

异步还没回来时用 `| null`，避免假装一定有值。

# 2. props 与 emits

```vue
<script setup lang="ts">
const props = withDefaults(
  defineProps<{ id: number; title?: string }>(),
  { title: "" },
);

const emit = defineEmits<{
  save: [id: number];
  cancel: [];
}>();
</script>
```

- 类型版 `defineProps<T>()` / `defineEmits<{…}>()` 是主流  
- 默认值用 `withDefaults`  

# 3. 模板与工具

- 用 **Vue - Official（Volar）**；别和旧 Vetur 混装  
- `vue-tsc` 做构建前类型检查（常挂在 `build` 脚本）  

# 4. 小结

- TS 语法在基础语言学；这里只管 props/emits/ref 泛型  
- 空状态写成 `T | null`，事件签名写进 `defineEmits`  

返回：[[00-总览]]
