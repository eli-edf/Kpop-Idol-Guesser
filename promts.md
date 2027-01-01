# Prompts used for OpenCode

## Week 49

### 02-12-2026
Read the information in README.md, then suggest next steps for me to make to start building the project. Create a functional makefile at the root of the project and it must be possible to write "make dev" to compile and run the project. 

Keep code simple, readable and include comments to aid in readability. Do not use unecessarily complicated or advanced code or libraries. The project code should be in python. Never edit README.md, REFLECTIONS.md or prompts.md.

### 04-12-2026

#### Prompt 1
Change it so that birthday is only month and day, without year, and so that it is a "higher" or "lower" response where january 1 is the highest and december 31 is the lowest.

Make it so that "Country" is "Born in". 

Add a category called "Position" where a kpop idol can be one or more of: vocalist, rapper, dancer, maknae, leader and visual. If they overlap and is only partly correct then write for example "correct: maknae" (do not write out what is incorrect, only what is correct. If nothing is correct then write incorrect).

Make it so that if the information isn't found easily online then it says "unknown" and if the category that is unknown is a "higher" "lower" category then leave it blank on whether it is higher or lower. 

Suggest future steps without implementing them. 

Keep code simple, readable and include comments to aid in readability. Do not use unnecessarily complicated or advanced code or libraries. The project code should be in pyhton. Never edit README.md, REFLECTIONS.md or promts.md.

#### Prompt 2
I would like to implement the suggestions. 

Start by moving idol data to a separate JSON/CSV with a documented source field so updates are easier and traceable.

Audit all the idol data collected and mark as unknown where suitable, either because there is no information or because there is large conflict. 

The order that should be used for positions is: Leader,Vocalist, Rapper, Dancer, Visual, then Maknae. I also want these to be the normalized values to be compared. 

Add fuzzy name matching and autocomplete for guesses and show category legend once per round. The autocomplete should be in the form of a list of possible guesses. 

Add unit tests where applicable. These should include compare_birthday, compare_position, unknown handling, and full compare_guess rows. 

Also append the number of idols, leave no group without any of it's members. 

Suggest future steps without implementing them. 

Keep code simple, readable and include comments to aid in readability. Do not use unnecessarily complicated or advanced code or libraries. The project code should be in pyhton. Never edit README.md, REFLECTIONS.md or promts.md.

## Week 50

### 08-12-2026

Implement so that arrowkey autocomplete works. 
Make the game more graphical so that there are boxes around every category, where if its correct the box is green, if its false its read, and if its partally correct then its yellow. Add pictures of the idols where their faces are seen. 
Make it so that character of the day is persistent. 

Suggest future steps without implementing them. 

Keep code simple, readable and include comments to aid in readability. Do not use unnecessarily complicated or advanced code or libraries. The project code should be in pyhton. Never edit README.md, REFLECTIONS.md or promts.md.

### 09-12-2026

#### Prompt 1
I would like you to make a web or gui version of this, whichever changes the least amount of code. 
Change it so that even if their is conflicting information on animals, take the one that is most used. 
Add more groups and solo idols to the game. I want there to be at least 150 possible idols to guess, including most of the most popular groups. 

Suggest future steps without implementing them. 

Keep code simple, readable and include comments to aid in readability. Do not use unnecessarily complicated or advanced code or libraries. The project code should be in pyhton. Never edit README.md, REFLECTIONS.md or promts.md.

#### Prompt 2
Make it so that typing make launches the web application and opens it directly. Keep make dev for terminal and make test for testing. 

Suggest future steps without implementing them. 

Keep code simple, readable and include comments to aid in readability. Do not use unnecessarily complicated or advanced code or libraries. The project code should be in pyhton. Never edit README.md, REFLECTIONS.md or promts.md.

#### Prompt 3
Add pictures of every single idol, preferrably official pictures of them from their companies. 

Suggest future steps without implementing them. 

Keep code simple, readable and include comments to aid in readability. Do not use unnecessarily complicated or advanced code or libraries. The project code should be in pyhton. Never edit README.md, REFLECTIONS.md or promts.md.