import React from 'react';
import '../../styles/Disclaimer.css';

interface DisclaimerProps {
  isOpen: boolean;
  onClose: () => void;
}

const Disclaimer: React.FC<DisclaimerProps> = ({ isOpen, onClose }) => {
  if (!isOpen) return null;

  return (
    <div className="disclaimer-overlay" onClick={onClose}>
      <div className="disclaimer-modal" onClick={(e) => e.stopPropagation()}>        <div className="disclaimer-header">
          <h2>使用者免責聲明</h2>
        </div>
        <div className="disclaimer-content">
          <section>
            <h3>一、前言說明</h3>
            <p>
              感謝您使用本工具。本工具為開發者基於學術研究與自我學習目的所製作的程式，旨在協助學生更便利地查詢學校校務系統的相關資訊，例如課表、成績、選課紀錄等。
            </p>
            <p>
              <strong>本工具為非官方系統，與任何學校單位無隸屬、代理、授權或合作關係。</strong>
            </p>
            <p>
              使用本工具即表示您已詳細閱讀、理解並同意下列所有條款。
            </p>
          </section>

          <section>
            <h3>二、關於帳號與資料安全</h3>
            
            <h4>不儲存使用者密碼</h4>
            <p>
              本工具在任何情況下絕對不會儲存、記錄、轉存或上傳使用者的帳號、密碼或其他敏感資訊。登入資訊僅在本地端記憶體中暫存，用於當次連線期間，連線結束後即自動清除。
            </p>

            <h4>不蒐集個資</h4>
            <p>
              本工具不會蒐集您的姓名、學號、身份證字號、學科成績等任何個人資訊。所有資料處理皆由使用者主動發起，且僅限於即時查詢用途。
            </p>

            <h4>不進行資料分析或共享</h4>
            <p>
              本工具不包含任何追蹤器（tracker）、第三方分析工具（如 Google Analytics）、廣告模組或資料上報機制，亦不會與任何第三方共享您的任何資訊。
            </p>
          </section>

          <section>
            <h3>三、合法性與使用風險</h3>
            
            <h4>使用風險由使用者承擔</h4>
            <p>
              本工具僅為學術用途所設計，並非供正式業務使用。使用者應清楚了解本工具的運作方式與潛在風險，並同意對自身使用行為負全部責任。若因使用本工具而導致帳號停權、資料錯誤、系統封鎖或其他損失，開發者不承擔任何法律責任或賠償義務。
            </p>

            <h4>不保證穩定與正確性</h4>
            <p>
              本工具的功能與內容係依學校網站當前架構開發，如遇學校系統更新或異常，可能導致工具無法正常運作或顯示錯誤資訊。開發者不保證其準確性、可用性或即時性。
            </p>

            <h4>禁止用於違法用途</h4>
            <p>
              禁止使用本工具從事任何違反法律、校規或資訊安全政策之行為，包括但不限於大量存取校務系統、破解帳號權限、非法擷取資料等行為。若有違法情事，相關法律責任由使用者自負。
            </p>
          </section>

          <section>
            <h3>四、開發者聲明</h3>
            
            <h4>開發者身份說明</h4>
            <p>
              本工具為個人學生在課餘時間自行開發，目的為提升使用者體驗與資訊便利性。並無營利動機，亦未向任何使用者收取費用或販售資料。
            </p>

            <h4>版本更新與中止服務</h4>
            <p>
              開發者保留隨時修改工具內容、更新功能或中止服務的權利，恕不另行通知。
            </p>
          </section>

          <section>
            <h3>五、其他條款</h3>
            <p>
              本免責聲明之內容如有未盡事宜，開發者有權隨時補充或修改。
            </p>
            <p>
              若您不同意本免責聲明之任何部分，請勿使用本工具。
            </p>
            <p>
              本聲明適用於所有版本之本工具，無論為線上版、桌面版、指令列介面或其他形式。
            </p>
          </section>
        </div>
        <div className="disclaimer-footer">
          <button className="disclaimer-confirm" onClick={onClose}>
            我已閱讀並同意
          </button>
        </div>
      </div>
    </div>
  );
};

export default Disclaimer;
