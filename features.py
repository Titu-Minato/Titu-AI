import datetime
import wikipedia
import pywhatkit
from speak import Say


def Time():
    time = datetime.datetime.now().strftime("%H:%M")
    Say(time)


def Date():
    date = datetime.date.today()  # getting the current day and
    Say(date)


def Day():
    day = datetime.datetime.now().strftime("%A")
    Say(day)


def execution(query):
    query = str(query)
    if "Time" in query:
        Time()

    elif 'Date' in query:
        Date()

    elif 'Day' in query:
        Day()


def execute(tag, query):
    if "Wikipedia" in tag:
        name = str(query).replace("Who is", "").replace("about", "").replace("What is", "")
        result = wikipedia.summary(name)
        Say(result)

    elif "Google" in tag:
        query = str(query).replace("google", "")
        query = query.replace("search", "")
        pywhatkit.search(query)
