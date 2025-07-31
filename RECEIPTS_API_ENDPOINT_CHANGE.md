# 前端 API 端點修改總結（修正版）

## 🔄 修改概述
根據 `backend/app/routers/receipts.py` 的實際實現，修改前端的 API 呼叫端點和資料處理邏輯。

## 📝 關鍵發現

### 1. 後端 API 返回結構的差異

**當前學期收據** (`GET /api/receipts/current/{student_id}`):
```json
{
  "success": true,
  "message": "成功獲取收據記錄",
  "data": {
    "student_id": "...",
    "receipt_items": [...],           // 注意：是 receipt_items
    "receipt_items_count": 5,
    "total_paid_amount": 12000,
    // ... 其他欄位
  }
}
```

**指定學期收據** (`GET /api/receipts/semester/{student_id}`):
```json
{
  "success": true,
  "message": "成功獲取 114-1 學期收據記錄",
  "data": {
    "receipts": [...],               // 注意：是 receipts，不是 receipt_items
    "receipts_count": 3,
    "paid_count": 2,
    // ... 其他欄位
  }
}
```

**PDF URL** (`POST /api/receipts/get_url`):
```json
{
  "success": true,
  "message": "...",
  "data": {                          // 注意：包在 data 物件中
    "pdf_url": "...",
    "pdf_filename": "...",
    "receipt_name": "..."
  }
}
```

## 🔧 前端適配邏輯

### 1. 資料欄位適配
```typescript
if (academicYear && semester) {
  // 學期收據 API 返回 data.receipts
  adaptedData = {
    ...responseData,
    payment_items: responseData.receipts || [],
    payment_items_count: responseData.receipts_count || 0
  };
} else {
  // 當前收據 API 返回 data.receipt_items
  adaptedData = {
    ...responseData,
    payment_items: responseData.receipt_items || [],
    payment_items_count: responseData.receipt_items_count || 0
  };
}
```

### 2. PDF URL 處理
```typescript
// 正確的 PDF URL 取用方式
if (result.success && result.data?.pdf_url) {
  setPdfViewUrl(result.data.pdf_url);  // 注意：是 result.data.pdf_url
  // ...
}
```

## 📍 使用的後端端點

1. **獲取當前學期收據**
   - 端點: `GET /api/receipts/current/{student_id}`
   - 返回: `data.receipt_items`

2. **獲取指定學期收據**
   - 端點: `GET /api/receipts/semester/{student_id}?academic_year=114&semester=1`
   - 返回: `data.receipts`

3. **獲取收據 PDF URL**
   - 端點: `POST /api/receipts/get_url`
   - 請求: `{receipt_item: {...}, student_id: "..."}`
   - 返回: `data.pdf_url`

## ⚠️ 注意事項

1. **欄位名稱不一致**: 當前學期用 `receipt_items`，指定學期用 `receipts`
2. **計數欄位不同**: 當前學期用 `receipt_items_count`，指定學期用 `receipts_count`
3. **PDF URL 結構**: 返回結果包在 `data` 物件中，不是直接在根層級
4. **不支援代理 URL**: 收據 API 只返回直接的 PDF URL，沒有 iframe 代理功能

## ✅ 修正後的邏輯

- 前端統一使用 `payment_items` 陣列
- 根據不同 API 端點適配不同的欄位名稱
- 直接使用 PDF URL 顯示，不再嘗試代理 URL
- 保持原有的 PaymentData 結構相容性
