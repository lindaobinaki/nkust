# 收據 API 修改總結

## 🔄 API 調用修改

### 原始實現（使用 Payments API）
```typescript
// 舊版：使用繳費 API 並在前端過濾
const response = await apiService.getCurrentPayments(user.student_id);
const paidItems = response.data.payment_items.filter(item => 
  item.status === '已繳費' || 
  item.paid_amount > 0 || 
  item.receipt_no
);
```

### 新實現（使用專門的 Receipts API）
```typescript
// 新版：直接使用後端收據 API
const response = await apiService.getCurrentReceipts(user.student_id);
// 後端已經過濾，直接使用 receipt_items
```

## 📊 新增的 API 介面

### ReceiptItem
```typescript
export interface ReceiptItem {
  academic_year?: string;
  semester?: string;
  fee_name: string;
  full_description?: string;
  amount: number;
  paid_amount: number;
  status: string;
  receipt_no?: string;
  receipt_date?: string;
  payment_method?: string;
  transaction_id?: string;
  fee_code?: string;
  go_selclick_params?: {...};
}
```

### ReceiptData
```typescript
export interface ReceiptData {
  student_id: string;
  student_name?: string;
  semester_info: {...};
  receipt_items: ReceiptItem[];  // 注意：不是 payment_items
  receipt_items_count?: number;
  total_paid_amount?: number;
  receipt_table_found?: boolean;
  // ... 其他欄位
}
```

## 🔗 新增的 API 方法

### 1. 獲取當前學期收據
```typescript
apiService.getCurrentReceipts(studentId: string): Promise<ReceiptResponse>
```
**後端端點：** `GET /api/receipts/current/{student_id}`

### 2. 獲取指定學期收據
```typescript
apiService.getSemesterReceipts(
  studentId: string, 
  academicYear: string, 
  semester: string
): Promise<ReceiptResponse>
```
**後端端點：** `GET /api/receipts/semester/{student_id}?academic_year=114&semester=1`

### 3. 獲取收據摘要
```typescript
apiService.getReceiptSummary(studentId: string): Promise<ReceiptSummaryResponse>
```
**後端端點：** `GET /api/receipts/summary/{student_id}`

### 4. 獲取收據 PDF URL
```typescript
apiService.getReceiptPdfUrl(
  receiptItem: ReceiptItem, 
  studentId: string
): Promise<{...}>
```
**後端端點：** `POST /api/receipts/get_url`

### 5. 查看收據 PDF
```typescript
apiService.viewReceiptPdf(
  receiptItem: ReceiptItem, 
  studentId: string
): Promise<{...}>
```
**後端端點：** `POST /api/receipts/view`

## 🔧 前端修改重點

### 1. receiptsScript.ts
- 更新 import 語句使用收據相關型別
- 修改 `fetchReceipts` 使用 `getCurrentReceipts` 和 `getSemesterReceipts`
- 修改 `handleViewHtml` 使用 `getReceiptPdfUrl`
- 更新欄位名稱從 `payment_items` 到 `receipt_items`

### 2. API 資料結構變更
- 資料型別從 `PaymentData` 改為 `ReceiptData`
- 項目陣列從 `payment_items` 改為 `receipt_items`
- 專門的收據欄位：`receipt_no`, `receipt_date`, `payment_method`

### 3. 錯誤處理
- 保持原有的錯誤處理邏輯
- 更新錯誤訊息以符合收據情境

## 🎯 優勢

1. **專門化：** 使用專門的收據 API，語意更清楚
2. **效能：** 後端直接過濾，減少前端處理
3. **擴展性：** 可以加入收據特有的功能
4. **一致性：** API 設計與收據業務邏輯一致

## 🧪 測試重點

1. 當前學期收據獲取
2. 指定學期收據獲取
3. 收據 PDF 查看功能
4. 收據摘要統計
5. 錯誤處理（無收據、網路錯誤等）

## 📝 注意事項

- 後端需要確保 `/api/receipts/` 端點正常運作
- 收據過濾邏輯現在在後端處理
- 前端不再需要手動過濾已繳費項目
- 保持向後相容性，繳費功能不受影響
