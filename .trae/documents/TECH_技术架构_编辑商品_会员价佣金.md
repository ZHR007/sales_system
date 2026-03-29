## 1.Architecture design
```mermaid
graph TD
  A["用户浏览器"] --> B["React 前端管理后台"]
  B --> C["Supabase SDK"]
  C --> D["Supabase Auth"]
  C --> E["Supabase Database (PostgreSQL)"]

  subgraph "Frontend Layer"
    B
  end

  subgraph "Service Layer (Provided by Supabase)"
    D
    E
  end
```

## 2.Technology Description
- Frontend: React@18 + TypeScript + React Router
- UI: Ant Design（或等价管理后台组件库）
- Backend: Supabase（Auth + PostgreSQL）

## 3.Route definitions
| Route | Purpose |
|-------|---------|
| /login | 登录页，完成认证并建立登录态 |
| /products | 商品列表页，查找商品并进入编辑 |
| /products/:productId/edit/member-commission | 编辑商品-会员价佣金页，维护各会员等级会员价与佣金 |

## 6.Data model(if applicable)

### 6.1 Data model definition
```mermaid
erDiagram
  PRODUCT ||--o{ PRODUCT_MEMBER_RULE : has
  MEMBER_LEVEL ||--o{ PRODUCT_MEMBER_RULE : applies

  PRODUCT {
    uuid id
    string name
    string sku_code
    datetime created_at
    datetime updated_at
  }

  MEMBER_LEVEL {
    uuid id
    string name
    int sort_no
    bool is_active
  }

  PRODUCT_MEMBER_RULE {
    uuid id
    uuid product_id
    uuid member_level_id
    decimal member_price
    decimal commission_rate
    decimal commission_amount
    datetime updated_at
  }
```

### 6.2 Data Definition Language
Product Table (products)
```
CREATE TABLE products (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  sku_code TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Member Level Table (member_levels)
```
CREATE TABLE member_levels (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  sort_no INT NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);
```

Member Price & Commission Table (product_member_rules)
```
CREATE TABLE product_member_rules (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  product_id UUID NOT NULL,
  member_level_id UUID NOT NULL,
  member_price NUMERIC(12,2),
  commission_rate NUMERIC(5,2),
  commission_amount NUMERIC(12,2),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uniq_product_member_level
  ON product_member_rules(product_id, member_level_id);

CREATE INDEX idx_pmr_product_id ON product_member_rules(product_id);
```

Permissions (建议)
```
GRANT SELECT ON products TO anon;
GRANT SELECT ON member_levels TO anon;
GRANT SELECT ON product_member_rules TO anon;

GRANT ALL PRIVILEGES ON products TO authenticated;
GRANT ALL PRIVILEGES ON member_levels TO authenticated;
GRANT ALL PRIVILEGES ON product_member_rules TO authenticated;
```
