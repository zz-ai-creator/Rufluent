import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, MenuButton, MenuList, MenuItem, MenuItemLink, MessageBarActions, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}

function Column() {
  if (window.buttonLabels) {
    const tile = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
      <path fill="currentColor" d="M4 4H16V16H4Z"/>
    </svg>
    const rows = window.expandedButtons ? [
      <MenuButton aria-expanded icon={tile}>إعدادات مساحة العمل المشتركة للفريق</MenuButton>,
      <MenuButton aria-expanded appearance="primary" size="small" icon={tile}>שיתוף מסמכי הפרויקט עם הצוות שלי</MenuButton>,
      <MenuButton aria-expanded appearance="outline" icon={tile}>Manage project notifications</MenuButton>,
      <MenuButton aria-expanded appearance="outline" size="large" icon={tile}>גישה לקבצים ולתיקיות משותפים</MenuButton>,
      <MenuButton aria-expanded appearance="subtle" icon={tile}>الملفات المشتركة</MenuButton>,
      <MenuButton aria-expanded appearance="transparent" menuIcon={tile}>אפשרויות הדפסה</MenuButton>,
      <MenuButton aria-expanded disabledFocusable icon={tile}>Workspace permissions</MenuButton>,
      <MenuButton aria-expanded disabled disabledFocusable appearance="outline">أرشيف المشروع</MenuButton>,
      <MenuButton aria-expanded disabled appearance="outline">תיקיות</MenuButton>,
      <MenuButton aria-expanded={false} appearance="outline" icon={tile}>Manage project notifications</MenuButton>,
      <MenuButton aria-expanded disabled appearance="primary" icon={tile}>הגדרות צוות</MenuButton>,
      <MenuButton aria-expanded disabledFocusable appearance="subtle" icon={tile}>إدارة الفريق</MenuButton>,
      <MenuButton aria-expanded disabled appearance="transparent" icon={tile}>Shared files</MenuButton>,
    ] : [
      <MenuButton>إعدادات مساحة العمل المشتركة للفريق</MenuButton>,
      <MenuButton size={window.messageActions ? undefined : 'small'} appearance="primary" icon={tile}>שיתוף מסמכי הפרויקט עם הצוות שלי</MenuButton>,
      <MenuButton size={window.messageActions ? 'medium' : undefined} icon={tile}>Manage project notifications</MenuButton>,
      <MenuButton size="large" icon={tile}>גישה לקבצים ולתיקיות משותפים</MenuButton>,
      <MenuButton appearance="subtle">تصدير التقارير الشهرية بصيغة PDF</MenuButton>,
      <MenuButton disabled>מסמכים שנערכו לאחרונה (2026)</MenuButton>,
      <MenuButton>ملفات</MenuButton>,
    ]
    return <div data-column="" style={{...stack,gap:window.expandedButtons?4:8,width:226}}>
      {rows.map((row,i)=>window.messageActions
        ? <MessageBarActions key={row.props.children}>{React.cloneElement(row,{style:{width:'100%'}})}</MessageBarActions>
        : React.cloneElement(row,{key:window.expandedButtons ? i : row.props.children}))}
    </div>
  }
  return <div data-column="" style={{...stack,width:226}}>
    <MenuList aria-label="Workspace actions">
      {window.subtitles ? <>
        <MenuItem subText="عرض الملفات التي شاركها أعضاء الفريق هذا الأسبوع" secondaryContent="Ctrl+O">فتح</MenuItem>
        <MenuItem subText="פתיחת דוח הפעילות של כל חברי הצוות לשנת 2026 (PDF), כולל פירוט שעות העבודה של כל פרויקט לפי חודשים" secondaryContent="F1">דוחות</MenuItem>
        <MenuItem subText="حدد الأشخاص الذين يمكنهم عرض هذا الملف أو تحريره في مساحة العمل المشتركة" hasSubmenu>مشاركة</MenuItem>
        <MenuItem subText="These settings apply to everyone in the current workspace." secondaryContent="Ctrl+K Ctrl+S">Project settings</MenuItem>
        <MenuItem subText="בחרו תיקייה חדשה מתוך תיקיות הצוות הזמינות בחשבון זה" hasSubmenu>העברה לתיקיית הפרויקט המשותפת</MenuItem>
        <MenuItem disabled subText="تبقى النسخة الأصلية متاحة لجميع أعضاء الفريق على الخادم" secondaryContent="Del">حذف النسخة المحلية</MenuItem>
        <MenuItem subText="Local copy" secondaryContent="Ctrl+S">Save</MenuItem>
      </> : window.bidiShortcuts ? <>
        <MenuItem secondaryContent="Ctrl+K Ctrl+C">הוספת הערה לבחירה</MenuItem>
        <MenuItemLink href="#manual" secondaryContent="Ctrl+Shift+K F1">قراءة دليل نشر المشروع (PDF)</MenuItemLink>
        <MenuItem subText="עדכון הצוות בשעה 12:30" secondaryContent="Ctrl+Alt+P Enter">פרסום השינויים בפרויקט</MenuItem>
        <MenuItem secondaryContent="Alt+F ثم O">فتح مجلد التقارير لعام ٢٠٢٦</MenuItem>
        <MenuItem subText="ללוח" secondaryContent="Ctrl+C">העתקה</MenuItem>
        <MenuItem disabled secondaryContent="Ctrl+Shift+D Del">إزالة الإشارات المرجعية القديمة</MenuItem>
      </> : window.shortcuts ? <>
        <MenuItem secondaryContent="Ctrl+K Ctrl+C">Comment selection</MenuItem>
        <MenuItemLink href="#manual" secondaryContent="Ctrl+Shift+K F1">Read deployment notes</MenuItemLink>
        <MenuItem subText="Share with the team" secondaryContent="Ctrl+Alt+P Enter">Publish pending changes</MenuItem>
        <MenuItem secondaryContent="Alt+F then O">Open project folder</MenuItem>
        <MenuItem subText="To clipboard" secondaryContent="Ctrl+C">Copy</MenuItem>
        <MenuItem disabled secondaryContent="Ctrl+Shift+D Del">Remove stale bookmarks</MenuItem>
        <MenuItem subText="Edit preferences" secondaryContent="Ctrl+K Ctrl+S">Keyboard shortcuts</MenuItem>
        <MenuItem secondaryContent="Ctrl+F">Search</MenuItem>
      </> : window.bidi ? <>
        <MenuItem secondaryContent="Ctrl+S">שמירת פרויקט</MenuItem>
        <MenuItemLink href="#manual" secondaryContent="F1">دليل النشر (PDF)</MenuItemLink>
        <MenuItem hasSubmenu>העברה אל תיקיית הפרויקט המשותפת</MenuItem>
        <MenuItem hasSubmenu subText="إدارة الوصول">مشاركة</MenuItem>
        <MenuItem hasSubmenu subText="עדכון 12:30">פתח את הגרסה האחרונה של מסמך 2026</MenuItem>
        <MenuItem disabled secondaryContent="Del">إزالة مساحة العمل من قائمة المفضلة</MenuItem>
        <MenuItem subText="الإصدار 2.1" secondaryContent="F2">إعدادات</MenuItem>
        <MenuItem secondaryContent="Ctrl+O">פתיחה</MenuItem>
        <MenuItem secondaryContent="F3">PDF (גרסה 3)</MenuItem>
        <MenuItem secondaryContent="Ctrl+P">حفظ الملف Report.pdf</MenuItem>
        <MenuItem hasSubmenu subText="Status: מוכן">דוח 2026!</MenuItem>
        <MenuItem hasSubmenu>عرض ١٢ ملفًا</MenuItem>
      </> : <>
        <MenuItem secondaryContent="Ctrl+S">Save changes to the current workspace</MenuItem>
        <MenuItemLink href="#manual" secondaryContent="F1">Read the desktop deployment guide</MenuItemLink>
        <MenuItem hasSubmenu>Publish to another workspace folder</MenuItem>
        <MenuItem hasSubmenu subText="Manage access">Share</MenuItem>
        <MenuItem hasSubmenu subText="Keep a copy">Move to another project folder</MenuItem>
        <MenuItem disabled secondaryContent="Del">Remove this workspace from favorites</MenuItem>
        <MenuItem subText="Customize this workspace" secondaryContent="F2">Settings</MenuItem>
        <MenuItem secondaryContent="Ctrl+O">Open</MenuItem>
      </>}
    </MenuList>
  </div>
}


function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Column/>
      <div dir="ltr"><Column/></div>
      <div dir="rtl"><Column/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
