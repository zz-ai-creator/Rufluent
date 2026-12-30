import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, Menu, MenuTrigger, MenuPopover, MenuList, MenuSplitGroup, MenuGroup, MenuGroupHeader, MenuDivider,
  MenuItem, MenuItemLink, MenuItemCheckbox, MenuItemRadio, MenuItemSwitch,
  webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M4 4H16V16H4Z"/>
</svg>

const flag = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M3 3H17L12 10L17 17H3Z"/>
</svg>

function Options() {
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="View options" hasIcons hasCheckmarks
      defaultCheckedValues={{extras:['timeline'],layout:['grid'],tools:['sync','notes']}}>
      <MenuItemCheckbox name="extras" value="timeline" icon={icon} subText="By date" secondaryContent="Ctrl+K Ctrl+T">Project timeline</MenuItemCheckbox>
      <MenuItemCheckbox name="extras" value="archive" secondaryContent="Ctrl+Shift+A F1">Archived documents</MenuItemCheckbox>
      <MenuItemRadio name="layout" value="list" icon={icon} secondaryContent="Ctrl+1">List view</MenuItemRadio>
      <MenuItemRadio name="layout" value="grid" subText="Show status" secondaryContent="Ctrl+Alt+D Enter">Detailed project grid</MenuItemRadio>
      <MenuItemSwitch name="tools" value="sync" icon={icon} subText="On this device" secondaryContent="Ctrl+K Ctrl+S">Sync documents</MenuItemSwitch>
      <MenuItemSwitch name="tools" value="calendar" disabled secondaryContent="Ctrl+Shift+C F2">Shared calendar</MenuItemSwitch>
      <MenuItemSwitch name="tools" value="offline" secondaryContent="O" switchIndicator={{children:flag}}>Offline mode</MenuItemSwitch>
      <MenuItemSwitch name="tools" value="notes" icon={icon} subText="Keep open" secondaryContent="N" switchIndicator={{children:flag}}>Quick notes</MenuItemSwitch>
    </MenuList>
  </div>
}

function SplitActions() {
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="File actions" hasIcons hasCheckmarks>
      <MenuSplitGroup aria-label="Open actions">
        <MenuItem>Open</MenuItem>
        <MenuItem hasSubmenu>More</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Save a local copy actions">
        <MenuItem icon={icon} subText="On this device">Save a local copy</MenuItem>
        <MenuItem hasSubmenu>Options</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Send a copy to another folder actions">
        <MenuItem>Send a copy to another folder</MenuItem>
        <MenuItem hasSubmenu aria-label="Send a copy to another folder options"/>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Publish actions">
        <MenuItem icon={icon} subText="To workspace" secondaryContent="F5">Publish</MenuItem>
        <MenuItem hasSubmenu aria-label="Publish options"/>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Archive actions">
        <MenuItem subText="Old records">Archive</MenuItem>
        <MenuItem>Later</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Send actions">
        <MenuItem>Send</MenuItem>
        <MenuItem>Share</MenuItem>
      </MenuSplitGroup>
    </MenuList>
    <MenuList aria-label="Quick actions">
      <MenuSplitGroup aria-label="Create a shared document actions">
        <MenuItem subText="For review">Create a shared document</MenuItem>
        <MenuItem hasSubmenu disabled>More</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Print actions">
        <MenuItem secondaryContent="Ctrl+P">Print</MenuItem>
        <MenuItem hasSubmenu>Other</MenuItem>
      </MenuSplitGroup>
    </MenuList>
  </div>
}

function Submenu({children, ...props}) {
  return <Menu open={false}>
    <MenuTrigger disableButtonEnhancement><MenuItem {...props}>{children}</MenuItem></MenuTrigger>
    <MenuPopover><MenuList><MenuItem>View</MenuItem></MenuList></MenuPopover>
  </Menu>
}

function SplitCaptions() {
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Project files">
      <MenuSplitGroup aria-label="Access">
        <MenuItem>גישה לקבצים ולתיקיות משותפים</MenuItem>
        <MenuItem subText="View only">Share</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Move">
        <MenuItem subText="Choose a destination">Move documents to another project folder</MenuItem>
        <MenuItem subText="محلي">Copy</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Restore">
        <MenuItem>Restore</MenuItem>
        <MenuItem disabled subText="Last week">שחזור</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Archive">
        <MenuItem>Archive completed project documents</MenuItem>
        <MenuItem hasSubmenu subText="Old files">More</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Download">
        <MenuItem subText="All languages">Download all available translations</MenuItem>
        <Submenu subText="PDF">تنزيل</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Publish">
        <MenuItem subText="Team only">Publish</MenuItem>
        <Submenu>Options</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Guide">
        <MenuItemLink href="#guide">Project handbook and release notes</MenuItemLink>
        <MenuItem subText="دليل">Help</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Print">
        <MenuItem subText="Printer settings">Print</MenuItem>
        <MenuItem secondaryContent="F2">Edit</MenuItem>
      </MenuSplitGroup>
    </MenuList>
  </div>
}

function SplitLinks() {
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Destinations">
      <MenuSplitGroup aria-label="Help">
        <MenuItemLink href="#guide" secondaryContent="F1">دليل</MenuItemLink>
        <MenuItemLink href="#help">Help</MenuItemLink>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Reports">
        <MenuItemLink href="#reports" icon={icon}>Shared project reports and charts</MenuItemLink>
        <MenuItemLink href="#charts">דוחות</MenuItemLink>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Documents">
        <MenuItem>Open</MenuItem>
        <MenuItemLink href="#docs" disabled>מסמכים</MenuItemLink>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Folder">
        <MenuItemLink href="#files">ملفات</MenuItemLink>
        <MenuItem secondaryContent="F2">Rename</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Account">
        <MenuItemLink href="#profile">Account settings</MenuItemLink>
        <Submenu>Options</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Project">
        <MenuItemLink href="#share">Share this project</MenuItemLink>
        <MenuItem hasSubmenu>שיתוף</MenuItem>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Publish">
        <MenuItem subText="To workspace">Publish</MenuItem>
        <Submenu>More</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Access">
        <MenuItem>גישה לקבצים ולתיקיות משותפים</MenuItem>
        <MenuItem hasSubmenu>More</MenuItem>
      </MenuSplitGroup>
    </MenuList>
  </div>
}

function SubmenuLabels() {
  const mark = <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
    <path fill="currentColor" d="M2 2H6V8H10V10H2Z"/>
  </svg>
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Submenus">
      <Submenu aria-label="Workspaces">Workspaces</Submenu>
      <Submenu content="שיתוף" subText="Send a link">Unused</Submenu>
      <Submenu icon={icon} secondaryContent="F1">دليل</Submenu>
      <Submenu icon={icon} subText="To workspace" secondaryContent="F5">Publish</Submenu>
      <Submenu subText="Choose a folder in another workspace or team">Send a copy to another project folder</Submenu>
      <Submenu aria-label="Save options" disabled subText="On this device" submenuIndicator={mark}>Save</Submenu>
      <Submenu checkmark={mark} content="Options" secondaryContent="Ctrl+P"/>
      <Submenu icon={icon} content="שליחה" subText="Send a copy" secondaryContent="F2" submenuIndicator={mark}/>
    </MenuList>
  </div>
}

function TriggerPairs() {
  const mark = <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
    <path fill="currentColor" d="M2 2H6V8H10V10H2Z"/>
  </svg>
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Document actions" hasIcons hasCheckmarks>
      <MenuSplitGroup aria-label="Open actions">
        <MenuItem>Open</MenuItem>
        <Submenu>More</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Save actions">
        <MenuItem subText="On this device">Save</MenuItem>
        <Submenu disabled aria-label="Save options" submenuIndicator={mark}>Options</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Send actions">
        <MenuItem>Send a copy to another folder</MenuItem>
        <Submenu>Share</Submenu>
      </MenuSplitGroup>
      <MenuSplitGroup aria-label="Publish actions">
        <MenuItem subText="To workspace" secondaryContent="F5">Publish</MenuItem>
        <Submenu>Options</Submenu>
      </MenuSplitGroup>
      <Submenu>Workspaces</Submenu>
      <Submenu>Invite collaborators to this workspace</Submenu>
    </MenuList>
  </div>
}

function Marks() {
  const small = <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
    <path fill="currentColor" d="M2 2H6V8H10V10H2Z"/>
  </svg>
  const large = <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
    <path fill="currentColor" d="M2 2H14V6H6V14H2Z"/>
  </svg>
  return <div data-column="" style={{...stack,width:260}}>
    <MenuList aria-label="Display" defaultCheckedValues={{view:['grid'],tools:['sync','locked','dates']}}>
      <MenuItem checkmark={{children:small}} secondaryContent="F1">Help topics</MenuItem>
      <MenuItemLink href="#docs" checkmark={{children:large}} secondaryContent="F2">Documentation</MenuItemLink>
      <MenuItemCheckbox name="tools" value="sync" checkmark={{children:small}} icon={icon}
        subText="On this device" secondaryContent="Ctrl+S">Sync</MenuItemCheckbox>
      <MenuItemCheckbox name="tools" value="backup" checkmark={{children:small}} icon={icon}>Backup</MenuItemCheckbox>
      <MenuItemRadio name="view" value="grid" checkmark={{children:large}} secondaryContent="Ctrl+G">Grid view</MenuItemRadio>
      <MenuItemRadio name="view" value="list" checkmark={{children:large}} secondaryContent="Ctrl+L">List view</MenuItemRadio>
      <MenuItemCheckbox name="tools" value="locked" checkmark={{children:small}} disabled>Restricted</MenuItemCheckbox>
      <MenuItemCheckbox name="tools" value="dates">Show dates</MenuItemCheckbox>
      <MenuItemLink href="#tools" icon={icon} aria-label="Tools" secondaryContent="F6"/>
      <MenuItemLink href="#history" icon={icon} aria-label="History" checkmark={{children:small}} secondaryContent="F7"/>
      <MenuItem checkmark={{children:small}} subText="Open in a separate window">Recent documents</MenuItem>
      <MenuItemLink href="#workspace" checkmark={{children:large}} icon={icon} secondaryContent="F8">Workspace configuration and permissions</MenuItemLink>
    </MenuList>
  </div>
}

function ContentSlots() {
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Reading" defaultCheckedValues={{view:['grid'],flags:['pin'],sync:['offline']}}>
      <MenuItem content="Print" secondaryContent="Ctrl+P">Unused</MenuItem>
      <MenuItemLink href="#help" content="دليل" secondaryContent="F1"/>
      <MenuItem content="שיתוף" hasSubmenu subText="Send a link"/>
      <MenuItemCheckbox name="flags" value="pin" content="Pin" subText="Keep visible" secondaryContent="F3">Unused</MenuItemCheckbox>
      <MenuItemRadio name="view" value="grid" content="Grid" secondaryContent="Ctrl+1"/>
      <MenuItemSwitch name="sync" value="offline" content="Offline" subText="Keep a copy">Unused</MenuItemSwitch>
      <MenuItem aria-label="Settings" icon={icon} subText="Unused" secondaryContent="F2"/>
      <MenuItem aria-label="Help" icon={icon} secondaryContent="F4"/>
      <MenuItemLink href="#guide" content="Guide" disabled secondaryContent="F5">Unused</MenuItemLink>
      <MenuItem content="Export" subText="Save as PDF" secondaryContent="Ctrl+E"/>
      <MenuItem subText="Save as PDF" secondaryContent="Ctrl+E">Export</MenuItem>
      <MenuItemLink href="#manual" secondaryContent="F6">Manual</MenuItemLink>
    </MenuList>
  </div>
}

function Headings() {
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Project">
      <MenuGroup>
        <MenuGroupHeader>ملفات المشروع (PDF 12)</MenuGroupHeader>
        <MenuItem subText="افتح الملف">Open</MenuItem>
      </MenuGroup>
      <MenuGroup>
        <MenuGroupHeader>דוחות שנתיים ופרטי גישה עבור כל חברי הפרויקט (Q4)</MenuGroupHeader>
        <MenuItem subText="דוחות">Reports</MenuItem>
      </MenuGroup>
      <MenuGroup>
        <MenuGroupHeader>إعدادات المشاركة لجميع أعضاء المشروع وفريق الدعم (2026)</MenuGroupHeader>
        <MenuItem disabled subText="مشاركة">Share</MenuItem>
      </MenuGroup>
      <MenuGroup>
        <MenuGroupHeader>פריטי ארכיון (2025)</MenuGroupHeader>
        <MenuItem subText="ארכיון">Archive</MenuItem>
      </MenuGroup>
    </MenuList>
  </div>
}

function Localized({language}) {
  const text = (en, ar, he) => [en, ar, he][language]
  return <div data-column="" style={{...stack,width:260}}>
    <MenuList aria-label="Document" defaultCheckedValues={{view:['comments']}}>
      <MenuItem secondaryContent="Ctrl+O">{text('Open','فتح مستند من مساحة العمل المشتركة','פתיחה')}</MenuItem>
      <MenuItem secondaryContent="Ctrl+Shift+E"
        subText={text('Keep comments','الاحتفاظ بالتعليقات والتغييرات الأخيرة','כולל הערות')}>
        {text('Export a copy as PDF','تصدير نسخة بصيغة PDF','ייצוא עותק של המסמך בפורמט PDF')}
      </MenuItem>
      <MenuItem hasSubmenu subText={text('Today, 12:30','اليوم، 12:30','היום, 12:30')}>
        {text('Recently opened documents','المستندات الأخيرة','מסמכים שנפתחו לאחרונה בפרויקט')}
      </MenuItem>
      <MenuItemCheckbox name="view" value="comments" secondaryContent="Ctrl+K Ctrl+C">
        {text('Show document comments','عرض التعليقات','הצגת כל ההערות במסמך')}
      </MenuItemCheckbox>
      <MenuItemLink href="#guide" secondaryContent="F1">
        {text('Help','دليل استخدام التطبيق (2026)','מדריך למשתמש (2026)')}
      </MenuItemLink>
      <MenuItem disabled secondaryContent={text('Delete','حذف','מחיקה')}>
        {text('Remove from shared documents','إزالة من المستندات المشتركة','הסרה')}
      </MenuItem>
      <MenuItem hasSubmenu>{text('Manage access','إدارة أذونات الوصول إلى المجلد المشترك','ניהול גישה')}</MenuItem>
      <MenuItem>{text('Version 2.1 (2026)','الإصدار 2.1 (2026)','גרסה 2.1 (2026)')}</MenuItem>
    </MenuList>
  </div>
}

function Column() {
  if(window.splitCaptions)return <SplitCaptions/>
  if(window.splitLinks)return <SplitLinks/>
  if(window.submenuLabels)return <SubmenuLabels/>
  if(window.headings)return <Headings/>
  if(window.contentSlots)return <ContentSlots/>
  if(window.marks)return <Marks/>
  if(window.triggerPairs)return <TriggerPairs/>
  if(window.splitActions)return <SplitActions/>
  if(window.selectable)return <Options/>
  return <div data-column="" style={{...stack, width:260}}>
    <MenuList aria-label="Document" hasIcons hasCheckmarks
      defaultCheckedValues={{extras:['dates'],layout:['grid'],sync:['local']}}>
      <MenuGroup>
        <MenuGroupHeader>File actions</MenuGroupHeader>
        <MenuItem icon={icon} subText="To clipboard" secondaryContent="Ctrl+C">Copy</MenuItem>
        <MenuItemLink href="#guide" secondaryContent="F1">Deployment guide</MenuItemLink>
        <MenuItem hasSubmenu>Access permissions</MenuItem>
        <MenuItem disabled secondaryContent="F2">Rename</MenuItem>
      </MenuGroup>
      <MenuDivider/>
      <MenuGroup>
        <MenuGroupHeader>View preferences</MenuGroupHeader>
        <MenuItemCheckbox name="extras" value="dates" icon={icon} subText="Show last modified" secondaryContent="D">Dates</MenuItemCheckbox>
        <MenuItemCheckbox name="extras" value="authors">Authors</MenuItemCheckbox>
        <MenuItemRadio name="layout" value="grid" secondaryContent="Ctrl+1">Grid</MenuItemRadio>
        <MenuItemRadio name="layout" value="list" secondaryContent="Ctrl+2">List</MenuItemRadio>
        <MenuItemSwitch name="sync" value="local" subText="Keep a copy">Sync</MenuItemSwitch>
        <MenuItemSwitch name="sync" value="cloud" icon={icon}>Backup</MenuItemSwitch>
      </MenuGroup>
    </MenuList>
  </div>
}

function Samples(){
  const [index,advance]=React.useState(0)
  const column=window.localized?<Localized language={index}/>:<Column/>
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>advance((index+1)%(window.localized?3:2))}>
      {window.localized?'Language':'Reverse'}
    </Button></div>
    <FluentProvider dir={index?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      {column}
      <div dir="ltr">{column}</div>
      <div dir="rtl">{column}</div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
