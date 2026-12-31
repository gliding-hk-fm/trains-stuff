import requests
import configparser
import os
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

from rich.console import Console
from rich.pretty import pprint
from rich.align import Align
from rich.tree import Tree
from rich.table import Table
from rich.console import Group
from rich.text import Text
from rich import box
from rich.style import Style
from rich.markup import escape

from textual.widgets import RichLog, Button, Static, Label, Input, Select, Rule, Checkbox
from textual.containers import Horizontal, Vertical, VerticalScroll, CenterMiddle, Center
from textual.app import App, ComposeResult
from textual.screen import Screen
from textual.theme import Theme
from textual import work

from config import *

base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))

with open(base / "operators.csv", "r") as f:
    data = csv.DictReader(f)
    for line in data:
        toc = line['code']
        name = line['long']
        operators.append((name, toc))

stations = []
with open(base / "stations.json", "r") as f:
    content = f.read()
    content = json.loads(content)
    for row in content:
        name = row['name']
        crs = row['crs']
        if (name, crs) in stations:
            pass
        else:
            stations.append((name, crs))

end_string = ""

route_tree = ""

crs_code = ""
time_win = ""

console = Console()

config = configparser.ConfigParser()

token_file = Path.home() / "token.ini"

if os.path.exists(token_file):
    config.read(token_file)
    request_token = config["Token"]["token"]
else:
    request_token = input("Please enter your request token.\n> ")
    with open(token_file, "w") as f:
        f.write("[Token]\n")
        f.write(f"token: {request_token}")
    print("Request token saved in file token.ini!")

headers = {"Authorization": f"Bearer {request_token}"}

response = requests.get("https://data.rtt.io/api/get_access_token", headers=headers, timeout=10)
access_token = response.json()['token']

headers = {"Authorization": f"Bearer {access_token}"}

main_theme = Theme(name="maintheme", primary="#4a9eff")

class MyApp(App):
    def on_mount(self):
        self.register_theme(main_theme)
        self.theme = "maintheme"
        self.push_screen(MenuScreen())

class StationSideBar(Static):
    DEFAULT_CSS = """
    StationSideBar Label {
        width: 100%;
        color: green;
    }
    """
    
    def compose(self) -> ComposeResult:
        with Vertical():
            #======= CRS and Time Window input field =======
            yield Label(content="Select station and enter time window (max 1439min)", markup=True)
            yield Select(options=stations, prompt="Select station...", id="crs_code")
            yield Input(placeholder="Enter time window...",max_length=4, id="time_win",type="integer")
            with Center():
                yield Button("View Station Board", id="submit-crs", variant="primary") 

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit-crs":
            global crs_code, time_win
            crs_code = self.query_one("#crs_code").value
            time_win = self.query_one("#time_win", Input).value
            self.screen.start_fetch(crs_code, time_win)

class FilterSideBar(Static):
    DEFAULT_CSS = """
        FilterSideBar Label {
            width: 100%;
            color: green;
        }
    
        #filters-header {
            width: 100%;
            color: green;
        }

        Checkbox {
            width: 100%;
            margin: 1 0 0 0;
        }
        """

    def compose(self) -> ComposeResult:
        yield Label(content="Filters", id="filters-header")
        yield Label(content="\nFilter by operator")
        yield Select(options=operators, allow_blank=False, id="operator-to-show")
        yield Label(content="\nFilter by status")
        yield Select(options=status_select_options, allow_blank=False, id="status-to-show")
        yield Label(content="\nFilter by arrival or departure")
        yield Select(options=arr_dep_options, allow_blank=False, id="arr-dep-to-show")
        yield Checkbox("Advanced (show junctions + passing points)", value=False, id="advanced-mode")
        with Center():
            yield Button("Update filters", id="submit-filters", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit-filters":
            global operator_filter, status_filter, arr_dep_filter, advanced_filter
            operator_filter = self.query_one("#operator-to-show").value
            status_filter = self.query_one("#status-to-show").value
            arr_dep_filter = self.query_one("#arr-dep-to-show").value
            advanced_filter = self.query_one("#advanced-mode", Checkbox).value
            if crs_code:
                self.screen.start_fetch(crs_code, time_win)

class RouteSideBar(Static):
    DEFAULT_CSS = """
        Label {
            width: 100%;
            color: green;
        }
        Checkbox {
            width: 100%;
            margin: 1 0 0 0;
        }
        """

    def compose(self) -> ComposeResult:
        yield Label(content="Enter train service UID")
        yield Input(placeholder="e.g. J32451 or gb-nr:J32451:2026-12-31", id="uid")
        yield Checkbox("Detailed route (junctions + passing points)", value=True, id="detailed-mode")
        with Center():
            yield Button("View route", id="submit-uid", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit-uid":
            global service_uid
            service_uid = self.query_one("#uid").value
            detailed = self.query_one("#detailed-mode", Checkbox).value
            self.screen.fetch_route(service_uid, detailed)
            

class MenuScreen(Screen):
    CSS = """
    Button:focus {
        text-style: bold;
    }

    Button {
        margin: 2;
    }
    """

    AUTO_FOCUS = ""
    
    def compose(self) -> ComposeResult:
        with CenterMiddle():
            yield Button(label="View Station Board",variant="primary",id="station_board")
            yield Button(label="View a Train Route",variant="primary",id="train_route")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "station_board":
            self.app.push_screen(TrainBoard())
        if event.button.id == "train_route":
            self.app.push_screen(TrainRoute())

class TrainRoute(Screen):
    CSS = """
    .with-border {
        border: solid green;
    }

    .dock {
        dock: left;
        width: 36%;
        height: 100%;
    }

    Button:focus {
        text-style: bold;
    }
    """

    AUTO_FOCUS = ""

    def compose(self) -> ComposeResult:
        yield RouteSideBar(classes="with-border dock")
        yield RichLog(highlight=False, markup=True, wrap=True, id="train-route", classes="with-border", auto_scroll=False)

    def on_mount(self) -> None:
        tree_log = self.query_one("#train-route")
        tree_log.styles.background = "black"
        if route_tree:
            tree_log.write(route_tree)
        else:
            tree_log.write(Text("Enter a service UID on the left and press View route.", style="dim"))

    @work(thread=True, exclusive=True)
    def fetch_route(self, uid, detailed=True):
        route_tree = fetch_train_data(uid, detailed)
        self.app.call_from_thread(self.show_route, route_tree)

    def show_route(self, tree):
        log = self.query_one("#train-route", RichLog)
        log.clear()
        log.write(tree)
        log.loading = False
        log.scroll_home()

class TrainBoard(Screen):
    CSS = """
    .with-border {
        border: solid green;
    }

    .dock {
        dock: left;
        width: 36%;
        height: 100%;
    }

    Button:focus {
        text-style: bold;
    }

    StationSideBar {
        height: 37%;
    }

    FilterSideBar {
        height: 63%;
    }
    """

    AUTO_FOCUS = ""
    
    def compose(self) -> ComposeResult:
        with Vertical(classes="dock"):
            yield StationSideBar(classes="with-border", id="station-sidebar")
            yield FilterSideBar(classes="with-border", id="filter-sidebar")
        yield RichLog(highlight=False, markup=True, wrap=True, id="train-board", classes="with-border", auto_scroll=False)

    def on_mount(self) -> None:
        text_log = self.query_one("#train-board")
        text_log.styles.background = "black"
        text_log.write(end_string)

    def read_advanced(self):
        global advanced_filter
        try:
            advanced_filter = self.query_one("#advanced-mode", Checkbox).value
        except Exception:
            pass
        return advanced_filter

    def start_fetch(self, crs, window):
        self.query_one("#train-board", RichLog).loading = True
        self.fetch_board(crs, window, self.read_advanced())

    @work(thread=True, exclusive=True)
    def fetch_board(self, crs, window, advanced=False):
        text = fetch_station_data(crs, window, advanced)
        self.app.call_from_thread(self.show_station_data, text)

    def show_station_data(self, text):
        log = self.query_one("#train-board", RichLog)
        log.clear()
        log.write(text)
        log.loading = False
        log.scroll_home()
        

def check_operator_col(code, name):
    if code not in special_operators:
        colour = operator_colours[code]
        return f"[bold {colour}]{name}[/bold {colour}]"
    else:
        if code == "GX":
            return f"[bold #e31220]Gatwick[/bold #e31220] [bold #ffffff]Express[/bold #ffffff]"
        elif code == "ES":
            return f"[bold #0c4df2]Euro[/bold #0c4df2][bold #ffe600]star[/bold #ffe600]"
        elif code == "FC":
            return f"[bold #0fb5fc]First[/bold #0fb5fc] [bold #0f4afc]Capital[/bold #0f4afc] [bold #9d0ffc]Connect[/bold #9d0ffc]"
        elif code == "GN":
            return f"[bold #9d0ffc]Great[/bold #9d0ffc] [bold #0fb5fc]Northern[/bold #0fb5fc]"
        elif code == "HX":
            return f"[bold #4d0269]Heathrow[/bold #4d0269] [bold #ffffff]Express[/bold #ffffff]"
        elif code == "LE":
            return f"[bold #e31220]Greater[/bold #e31220] [bold #ffffff]Anglia[/bold #ffffff]"
        elif code == "LR":
            return f"[bold #fc7819]Network[/bold #fc7819] [bold #024ca1]Rail[/bold #024ca1]"
        elif code == "LT":
            return f"[bold #f5020b]London[/bold #f5020b] [bold #0231d9]Underground[/bold #0231d9]"
        elif code == "XC":
            return f"[bold #e31220]Cross[/bold #e31220] [bold #ffffff]Country[/bold #ffffff]"
        elif code == "XM":
            return f"[bold #0dff00]Christmas[/bold #0dff00] [bold #ff0000]Special[/bold #ff0000]"

'''
reqst = requests.get("https://data.rtt.io/rtt/service", headers=headers, params={"uniqueIdentity": "gb-nr:L19619:2026-12-30"}, timeout=10).json()
pprint(reqst)
stops = reqst['service']['locations']
for stop in stops:
    print(stop['location']['description'])

quit()
'''


def normalise_uid(uid):
    """Accept a bare service UID (J32451), namespace:identity, or a full
    uniqueIdentity (gb-nr:J32451:2026-12-31) and always return a full
    uniqueIdentity, filling in namespace gb-nr and today's date as needed."""
    uid = (uid or "").strip()
    if not uid:
        return uid
    parts = uid.split(":")
    if len(parts) >= 3:
        return uid
    today = datetime.now().strftime("%Y-%m-%d")
    if len(parts) == 2:
        return f"{parts[0]}:{parts[1].strip().upper()}:{today}"
    return f"gb-nr:{uid.upper()}:{today}"


def _safe_json(response):
    try:
        data = response.json()
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _fmt_time(iso):
    if not iso or len(iso) < 16:
        return ""
    return iso[11:16]


def _activity_time(activity):
    """Return a time string for an arrival/departure/pass block, showing the
    live time (coloured) if it differs from the scheduled one."""
    if not isinstance(activity, dict):
        return ""
    sched = _fmt_time(activity.get("scheduleAdvertised") or activity.get("scheduleInternal"))
    live = _fmt_time(activity.get("realtimeActual") or activity.get("realtimeForecast"))
    if not live or not sched or live == sched:
        return sched or live
    colour = "#e31220" if live > sched else "#15ff00"
    return f"[{colour}]{sched}→{live}[/{colour}]"


def _is_stop(stop):
    """True if the train calls (or starts/terminates) here, False for a
    passing point or junction."""
    temporal = stop.get("temporalData") or {}
    display_as = temporal.get("displayAs")
    if display_as == "PASS":
        return False
    if display_as in ("CALL", "STARTS", "TERMINATES"):
        return True
    return bool(temporal.get("arrival") or temporal.get("departure"))


def _platform(stop):
    metadata = stop.get("locationMetadata") or {}
    platform = metadata.get("platform") or {}
    return platform.get("actual") or platform.get("planned") or ""


def _pass_time(stop):
    temporal = stop.get("temporalData") or {}
    pass_time = temporal.get("pass") or {}
    return _fmt_time(pass_time.get("scheduleInternal") or pass_time.get("scheduleAdvertised")) or _fmt_time(
        pass_time.get("realtimeActual") or pass_time.get("realtimeForecast")
    )


def _location_cells(stop):
    location = stop.get("location") or {}
    temporal = stop.get("temporalData") or {}
    metadata = stop.get("locationMetadata") or {}

    name = escape(str(location.get("description") or "Unknown location"))
    codes = location.get("shortCodes") or location.get("longCodes") or []
    crs = escape(str(codes[0])) if codes else ""
    display_as = temporal.get("displayAs")
    cancelled = display_as == "CANCELLED" or temporal.get("status") == "CANCELLED"

    notes = []
    if cancelled:
        notes.append("[bold #e31220]cancelled[/bold #e31220]")
    elif display_as == "DIVERTED":
        notes.append("[bold #e31220]diverted[/bold #e31220]")
    elif display_as == "STARTS":
        notes.append("starts here")
    elif display_as == "TERMINATES":
        notes.append("terminates here")
    if metadata.get("isRequestStop"):
        notes.append("request stop")

    if _is_stop(stop):
        arrival = temporal.get("arrival") or {}
        departure = temporal.get("departure") or {}
        return {
            "name": f"[bold #e31220]{name}[/bold #e31220]" if cancelled else f"[bold]{name}[/bold]",
            "crs": crs,
            "arr": _activity_time(arrival),
            "dep": _activity_time(departure),
            "platform": escape(str(_platform(stop))),
            "notes": ", ".join(notes),
            "pass": False,
        }

    t = _pass_time(stop)
    notes.insert(0, f"pass {t}" if t else "pass")
    return {
        "name": name,
        "crs": crs,
        "arr": "",
        "dep": "",
        "platform": escape(str(_platform(stop))),
        "notes": ", ".join(notes),
        "pass": True,
    }


def build_route_table(stops, detailed, uid, note=""):
    """Render a list of service locations as a table. In detailed mode every
    location is listed (stops plus junctions/passing points); otherwise only
    the stops the train actually calls at."""
    total = len(stops)
    n_stops = sum(1 for s in stops if _is_stop(s))
    n_pass = total - n_stops

    if detailed:
        shown = stops
    else:
        shown = [s for s in stops if _is_stop(s)] or stops

    first_name = escape(str((stops[0].get("location") or {}).get("description") or "Origin"))
    last_name = escape(str((stops[-1].get("location") or {}).get("description") or "Destination"))

    title = Text()
    title.append(f"{first_name} → {last_name}\n", style="bold")
    title.append(uid, style="dim")
    if detailed:
        title.append(f"  ·  {n_stops} stops, {n_pass} passing points (detailed)", style="dim")
    else:
        hidden = f"  ·  {n_pass} passing points hidden, tick Detailed route to show them" if n_pass else ""
        title.append(f"  ·  {n_stops} stops{hidden}", style="dim")

    table = Table(box=box.SIMPLE_HEAD, header_style="bold cyan", padding=(0, 1), show_edge=False)
    table.add_column("#", justify="right", style="dim", no_wrap=True)
    table.add_column("Location")
    table.add_column("CRS", no_wrap=True)
    table.add_column("Arr", justify="right", no_wrap=True)
    table.add_column("Dep", justify="right", no_wrap=True)
    table.add_column("Plat", no_wrap=True)
    table.add_column("Notes")

    for i, stop in enumerate(shown, 1):
        c = _location_cells(stop)
        row_style = Style(dim=True) if c["pass"] else None
        table.add_row(str(i), c["name"], c["crs"], c["arr"], c["dep"], c["platform"], c["notes"], style=row_style)

    parts = []
    if note:
        parts.append(Text.from_markup(note))
    parts.append(title)
    parts.append(table)
    return Group(*parts)


def fetch_train_data(uid, detailed=True):
    uid = normalise_uid(uid)
    if not uid:
        return "[bold #e31220]Enter a service UID[/bold #e31220]"

    params = {"uniqueIdentity": uid}
    if detailed:
        params["detailed"] = "true"

    def request(p):
        return requests.get("https://data.rtt.io/rtt/service", headers=headers, params=p, timeout=15)

    try:
        response = request(params)
    except Exception:
        return "[bold #e31220]Server failed to connect[/bold #e31220]"

    if response.status_code == 429:
        return "[bold #e31220]Rate limit exceeded (err:tr)[/bold #e31220]"

    payload = _safe_json(response)
    note = ""

    # Detailed mode needs the allowDetailed entitlement on the token. If the
    # token doesn't have it, fall back to the standard route.
    if detailed and (response.status_code in (401, 403) or "service" not in payload):
        detailed = False
        note = "[#ffcc00]Detailed mode isn't available on this token (it needs the allowDetailed entitlement), showing stops only.[/#ffcc00]"
        try:
            response = request({"uniqueIdentity": uid})
        except Exception:
            return "[bold #e31220]Server failed to connect[/bold #e31220]"
        if response.status_code == 429:
            return "[bold #e31220]Rate limit exceeded (err:tr)[/bold #e31220]"
        payload = _safe_json(response)

    service = payload.get("service")
    if not isinstance(service, dict):
        error = payload.get("error") or payload.get("message") or f"HTTP {response.status_code}"
        return f"[bold #e31220]Could not load {escape(uid)}: {escape(str(error))}[/bold #e31220]"

    stops = service.get("locations") or []
    if not stops:
        return f"[bold #e31220]No locations returned for {escape(uid)}[/bold #e31220]"

    return build_route_table(stops, detailed, uid, note)


def fetch_service_locations(uid, detailed=True):
    """Fetch one service's full location list. Returns (stops, error) where
    error is None, "rate", "connect" or "error"."""
    uid = normalise_uid(uid)
    params = {"uniqueIdentity": uid}
    if detailed:
        params["detailed"] = "true"
    try:
        r = requests.get("https://data.rtt.io/rtt/service", headers=headers, params=params, timeout=15)
    except Exception:
        return [], "connect"
    if r.status_code == 429:
        return [], "rate"
    payload = _safe_json(r)
    if detailed and (r.status_code in (401, 403) or "service" not in payload):
        try:
            r = requests.get("https://data.rtt.io/rtt/service", headers=headers, params={"uniqueIdentity": uid}, timeout=15)
        except Exception:
            return [], "connect"
        if r.status_code == 429:
            return [], "rate"
        payload = _safe_json(r)
    svc = payload.get("service")
    if not isinstance(svc, dict):
        return [], "error"
    return svc.get("locations") or [], None


def format_route_chain(stops):
    """One-line chain of every location on the service: stops in bold,
    junctions and passing points dimmed with their pass time."""
    parts = []
    for stop in stops:
        loc = stop.get("location") or {}
        name = escape(str(loc.get("description") or "?"))
        if _is_stop(stop):
            parts.append(f"[bold]{name}[/bold]")
        else:
            t = _pass_time(stop)
            parts.append(f"[dim]{name} {t}[/dim]" if t else f"[dim]{name}[/dim]")
    return " → ".join(parts)


def fetch_station_data(crs, window, advanced=False):
    try:
        train_board = requests.get("https://data.rtt.io/gb-nr/location", headers=headers, params={"code": crs, "timeWindow": window}, timeout=10)
        if train_board.status_code == 429:
            return "[bold #e31220]Rate limit exceeded (err:tb)[/bold #e31220]"
    except Exception as e:
        return f"[bold #e31220]Server failed to connect[/bold #e31220]"
    

    try:
        services = train_board.json()['services']
    except Exception as e:
        return f"[bold #e31220]No trains found, or invalid CRS code[/bold #e31220]"
    end_string = ""
    advanced_rate_limited = False

    for train in services:
        
        departure = False
        arrival = False
        cancelled = False

        late_arr = False
        early_arr = False
        late_dep = False
        early_dep = False

        #stops = []

        origin = train['origin'][0]['location']['description']
        destination = train['destination'][0]['location']['description']
        operator_code = train['scheduleMetadata']['operator']['code']
        operator_name = train['scheduleMetadata']['operator']['name']
        train_uid = train['scheduleMetadata']['uniqueIdentity']
        '''
        try:
            stops_reqst = requests.get("https://data.rtt.io/rtt/service", headers=headers, timeout=10, params={"uniqueIdentity": train_uid}).json()
            if stops_reqst.status_code == 429:
                return "[bold #e31220]Rate limit exceeded (err:sr)[/bold #e31220]"
        except Exception as e:
            pass

        stops_reqst = stops_reqst['service']['locations']

        for stop in stops_reqst:
            stop_crs = stop['location']['shortCodes'][0]
            stop_name = stop['location']['description']
            stops.append((stop_name, stop_crs))
        '''

        if "departure" in train['temporalData'].keys():
            dep = train['temporalData']['departure']
            scheduled_dep_time = datetime.fromisoformat(dep['scheduleAdvertised'])
            actual_dep_time = datetime.fromisoformat(dep.get('realtimeForecast', dep['scheduleAdvertised']))
            departure = True
            cancelled = train['temporalData']['departure']['isCancelled']
        if "arrival" in train['temporalData'].keys():
            arr = train['temporalData']['arrival']
            scheduled_arr_time = datetime.fromisoformat(arr['scheduleAdvertised'])
            actual_arr_time = datetime.fromisoformat(arr.get('realtimeForecast', arr['scheduleAdvertised']))
            arrival = True
            cancelled = train['temporalData']['arrival']['isCancelled']

        if arrival:
            tdelta_arr = actual_arr_time - scheduled_arr_time
            delay_arr = int(tdelta_arr.total_seconds() // 60)
            if delay_arr != 0:
                if delay_arr > 0:
                    late_arr = True
                    early_arr = False
                elif delay_arr < 0:
                    early_arr = True
                    late_arr = False
                else:
                    pass

        if departure:
            tdelta_dep = actual_dep_time - scheduled_dep_time
            delay_dep = int(tdelta_dep.total_seconds() // 60)
            if delay_dep != 0:
                if delay_dep > 0:
                    late_dep = True
                    early_dep = False
                elif delay_dep < 0:
                    early_dep = True
                    late_dep = False
                else:
                    pass

        #Skips the rest of the code and loop starts next iteration if conditions set by filter do not apply to the current train (based on train operator)
        if operator_filter != "All":
            if operator_filter != operator_code:
                continue
        else:
            pass

        #Skips the rest of the code and loop starts next iteration if conditions set by filter do not apply to the current train (based on timing status)
        match status_filter:
            case "All":
                pass
            case "On Time":
                if (departure and late_dep) or (arrival and late_arr) or cancelled:
                    continue
            case "Delayed":
                if not ((late_dep and departure) or (late_arr and arrival)) or cancelled:
                    continue
            case "Early":
                if not ((departure and early_dep) or (early_arr and arrival)) or cancelled:
                    continue
            case "Cancelled":
                if not cancelled:
                    continue

        #Skips the rest of the code and loop starts next iteration if conditions set by filter do not apply to the current train (based on whether train is an an arrival or a departure)
        match arr_dep_filter:
            case "All":
                pass
            case "Arrival":
                if not arrival:
                    continue
            case "Departure":
                if not departure:
                    continue

        operator_styled = check_operator_col(operator_code, operator_name)
        end_string += operator_styled
        end_string += f" {origin} -> {destination} "
        if (departure and late_dep) or (arrival and late_arr):
            end_string += "[bold #e31220]Delayed[/bold #e31220]"
        elif cancelled:
            end_string += "[bold #e31220]Cancelled[/bold #e31220]"
        else:
            end_string += "[bold #15ff00]On Time[/bold #15ff00]"

        if arrival:
            if late_arr:
                end_string += "\nArrival: "
                end_string += f"[strike]{str(scheduled_arr_time)[11:16]}[/strike]"
                end_string += f"[bold #e31220] {str(actual_arr_time)[11:16]} [/bold #e31220]"
                end_string += f"[bold #e31220]({abs(delay_arr)} min late)[/bold #e31220]"
            elif early_arr:
                end_string += "\nArrival: "
                end_string += f"[strike]{str(scheduled_arr_time)[11:16]}[/strike]"
                end_string += f"[bold #15ff00] {str(actual_arr_time)[11:16]} [/bold #15ff00]"
                end_string += f"[bold #15ff00]({abs(delay_arr)} min early)[/bold #15ff00]"
            else:
                end_string += f"\nArrival: {str(actual_arr_time)[11:16]}"
        if departure:
            if late_dep:
                end_string += "\nDeparture: "
                end_string += f"[strike]{str(scheduled_dep_time)[11:16]}[/strike]"
                end_string += f"[bold #e31220] {str(actual_dep_time)[11:16]} [/bold #e31220]"
                end_string += f"[bold #e31220]({abs(delay_dep)} min late)[/bold #e31220]"
            elif early_dep:
                end_string += "\nDeparture: "
                end_string += f"[strike]{str(scheduled_dep_time)[11:16]}[/strike]"
                end_string += f"[bold #15ff00] {str(actual_dep_time)[11:16]} [/bold #15ff00]"
                end_string += f"[bold #15ff00]({abs(delay_dep)} min early)[/bold #15ff00]"
            else:
                end_string += f"\nDeparture: {str(actual_dep_time)[11:16]}"

        end_string += f"\nUnique Identity: {train_uid}"

        if advanced:
            if advanced_rate_limited:
                end_string += "\nRoute: [dim]skipped (rate limit reached)[/dim]"
            else:
                stops, err = fetch_service_locations(train_uid)
                if err == "rate":
                    advanced_rate_limited = True
                    end_string += "\nRoute: [dim]skipped (rate limit reached)[/dim]"
                elif err:
                    end_string += "\nRoute: [dim]could not load route[/dim]"
                else:
                    end_string += "\nRoute: " + format_route_chain(stops)

        end_string += "\n\n"

    if end_string == "":
        return "[bold #e31220]No trains match the selected filters[/bold #e31220]"
    return end_string

if __name__ == "__main__":
    app = MyApp()
    app.run()