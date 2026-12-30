"""Render in an isolated Word instance with updated indexes."""
from pathlib import Path
import sys
import win32com.client as com
target=Path('docs/academic').resolve()
a=com.DispatchEx('Word.Application')
a.Visible=False
a.DisplayAlerts=0
a.AutomationSecurity=3
try:
    for name in sys.argv[1:]:
        f=Path('../release-work/RailOpt_AI_'+name+'.docx').resolve()
        d=a.Documents.Open(str(f),ReadOnly=True,AddToRecentFiles=False)
        try:
            d.Fields.Update()
            for _ in range(2):
                d.Repaginate()
                for t in d.TablesOfContents:t.Update()
            print(name,d.ComputeStatistics(2),d.TablesOfContents.Count,flush=True)
            if name=='Complete_Project_Report':
                d.RemovePersonalInformation=True
                d.SaveAs2(str(target/f.name),FileFormat=16,AddToRecentFiles=False)
            d.ExportAsFixedFormat(str(target/(f.stem+'.pdf')),17,IncludeDocProps=False,CreateBookmarks=1)
        finally:d.Close(False)
finally:a.Quit()
