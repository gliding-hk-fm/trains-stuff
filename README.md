# UK Real Time Train Terminal App #

### WHAT IS THIS REPO FOR? ###

This is a repository containing all the code and data used for my real time trains app, built in Python using the Realtime Trains API to get all the train data, then sticking it through a bunch of analysis and formatting etc. to make it look nice in the terminal.
___
### WHAT IS THE APP? ###

This is a CLI app built in Python where you can fetch the train board data for any National Railway station in the UK for up to 23hr 59min into the future. You can also look up the Service UID for any train, and it will show a detailed route plan for that train. It has a fancy layout, fancy colours and even fancier widgets and buttons.
___
### HOW DO I USE IT? ###
All you need to do is go to the dist folder in the repository and download `Terminal Trains.exe`. Don't open it yet though.

Done that? Nice. Now head over to the [Realtime Trains API](https://api-portal.rtt.io/welcome/) account login portal. Register for a new account if you don't have one already. Verify your email address etc etc. Once signed in, zip on back to the [Realtime Trains API](https://api-portal.rtt.io/welcome/) and press "Request new token". Read and accept the terms and conditions, then press "Request token" again, and it should take you to the API Dashboard. Here, you can view all your API tokens. For now, click on the one you just created.

Welcome to the Token Detais menu! It should look like this screenshot (sensitive info redacted for privacy):
![Redacted Screenshot of Token Details menu](screenshots/setup_instructions/token_details.png)

The thing you want to make a note of is the long string of text in this section here, which has been indicated with some very conveniently placed arrows:
![Redacted close up screenshot of request token](screenshots/setup_instructions/request_token_arrows.png)
Click the copy button to save that long string. This is your 'Request Token', which you will need later. Keep it handy!

Almost there now. Go back to your folder, open `Terminal Trains.exe`.

On the first time you run `Terminal Trains.exe` on your device/in that folder, the program will ask you to input your Realtime Trains API request token into the terminal. Remember that thing you copied earlier? That was the request token. Ok, now remember. Get it right this first time. Don't screw up the ctrl+v. Come on. You can do this.

...entered it into the terminal?

Grrrreat! As the terminal will spit out, that token is now saved in a trusty file called `token.ini`. It's not a virus. I promise. `token.ini` is a small settings file that the program will read from every time it starts up. So you don't have to lift a finger when it comes to token handling and processing now, that's all covered! 

From here on, the app should be fully functional. As far as I am concerned, the free version of the Realtime Trains API allows for 10 requests per minute, so basically you can either view a station board or a train's route 10 times every minute. Upgrading your token subcription improves the perks, however. Your choice though.
___
### RUNNING ON MACOS (Apple Silicon) ###

1. Download/unzip this folder somewhere (e.g. your Downloads or Documents).
2. Double-click **`Terminal Trains.command`**. Terminal opens and the app starts.
   The first time, it sets up its own Python environment in `.venv` and asks for your
   Realtime Trains request token if you don't have a `token.ini` yet; after that it
   just opens the app.
3. If macOS blocks it the first time ("could not be executed" or a Gatekeeper warning),
   right-click the file, choose **Open**, then **Open** again. Or run once in Terminal:
   `xattr -dr com.apple.quarantine /path/to/this/folder`

**Detailed route view:** on the "View a Train Route" screen, the route is shown as a
table (Location, CRS, Arr, Dep, Plat, Notes). Leave the "Detailed route" box ticked to
see every location the train passes, including junctions and stations it does *not*
stop at (dimmed rows, pass time in Notes). Untick it to see only the stops; the header
tells you how many passing points are hidden. Detailed mode uses the API's
`detailed=true` flag and needs the `allowDetailed` entitlement on your token; without it
the app falls back to stops only and says so.
The UID box accepts a bare service UID like `J32451` (it fills in
`gb-nr:J32451:<today>` for you) or a full unique identity like `gb-nr:J32451:2026-12-31`.

**Advanced station board:** on the "View Station Board" screen, tick "Advanced (show
junctions + passing points)" in the filter sidebar and press **Update filters** (or
View Station Board). Each train then also gets a "Route:" line listing every location
on its service, with stops in bold and junctions/passing points dimmed with their pass
time. This makes one extra API request per train shown, so it uses up your rate limit
faster; if the limit is hit, the remaining trains say so instead of failing.

**Standalone app (optional):** double-click **`Build macOS App.command`** once. It
builds `dist/Terminal Trains`, a single arm64 executable with Python and the libraries
bundled in (built with PyInstaller, `--noupx` so it doesn't corrupt the arm64 binary).
After that, `Terminal Trains.command` launches that standalone binary instead of the
virtual environment.
___
### Credits ###
API used for live train and station data: Realtime Trains API (https://www.realtimetrains.com)
Creator of Realtime Trains API: Realtime Trains (https://github.com/realtimetrains)
List of all train operators used by API (operators.csv): nr-reference-data Github Repo, by Realtime Trains (https://github.com/realtimetrains/nr-reference-data/blob/main/operators.csv)

External Python libraries: Textual and Rich, by Will McGugan (https://github.com/willmcgugan)

JSON file of all UK Network Railway Station identifiers (stations.json): nullpixel (https://github.com/nullpixel), AKA Jamie Bishop (https://github.com/jamiebishop)
