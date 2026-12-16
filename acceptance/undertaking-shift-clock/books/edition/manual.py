from first_shift import *
from door import frontmatter
from nine_bells import start
from galleries import galleries
from town import town
from stewards import stewards
from practice import practice
from trade_school import trade
from offices import offices
from franchise import franchise
from almanac import finish
def layout():
 frontmatter()
 start()
 galleries()
 town()
 stewards()
 practice()
 trade()
 offices()
 franchise()
 finish()
if __name__=='__main__':
 layout()
 run('first-shift',draft='--draft' in sys.argv)
