from pygments.style import Style
from pygments.token import Token, Comment, Keyword, Name, String, \
     Error, Generic, Number, Operator

class VSE(Style):
    styles = {
        Token:                  '',
        Comment:                '#3a7f1a',  # Green
        Keyword:                '#2257e7',  # Blue
        Name:                   "#000000",  # Light Green
        String:                 '#df6400',
        Number:                 "#20d370",  # Pale Green
        Operator:               "#000000"   # White
    }
