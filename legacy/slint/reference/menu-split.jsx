import {Dismiss20Regular} from "@fluentui/react-icons";
import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,MenuList,MenuItem,MenuItemLink,MenuSplitGroup} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
window.show=({dark,rtl,disabled,multiline})=>{
 window.events=[];
 const log=id=>e=>{e.preventDefault();events.push(id)};
 root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:220}}>
 <MenuList style={{position:'absolute',left:24,top:20,width:252}}>
 <MenuItemLink href="#guide" secondaryContent="F1" onClick={log("guide")}>Guide</MenuItemLink>
 <MenuSplitGroup>
 <MenuItem subText={multiline?"Save a draft":undefined} onClick={log("save")}>Save</MenuItem>
 <MenuItem disabled={disabled} onClick={log("copy")}>Copy</MenuItem>
 </MenuSplitGroup>
 <MenuSplitGroup>
 <MenuItem onClick={log("build")}>Build</MenuItem>
 <MenuItem onClick={log("run")}>Run</MenuItem>
 </MenuSplitGroup>
 <MenuItemLink disabled href="#locked" onClick={log("locked")}>Locked</MenuItemLink>
 <MenuItem subText={multiline?"Close all":undefined} secondaryContent={multiline?"Ctrl+C":undefined} icon={multiline?<Dismiss20Regular/>:undefined} onClick={log("close")}>Close</MenuItem>
 </MenuList>
 </FluentProvider>);
};
