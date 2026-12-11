# Browser sessions

Experimental Chromium Manifest V3 extension. In Chrome or Edge, open the extensions page, enable Developer mode, select Load unpacked and select this directory.

Click the extension icon to manually checkpoint the current window. Preview lists saved URLs; reopening creates a new browser window and does not close existing tabs. Only HTTP(S) tabs are saved, and incognito tabs are excluded. This does not restore scroll position, page contents, forms, cookies, passwords, browser history or closed tabs that were never checkpointed.

Saved URLs remain in extension local storage, not a remote service. URLs can contain sensitive information. Delete sessions you no longer need. The extension requests tabs and storage access to perform these operations. It is not yet connected to the Python timeline.
