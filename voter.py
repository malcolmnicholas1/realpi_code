# 🗳️ voter.py: The Voter of Our Sorting Machine!
#
# The camera takes 3 pictures of each shape.
# The Detective guesses the shape in each picture.
# The Voter counts the guesses, and the shape with the MOST votes wins!
#
# Example:  cube, cube, sphere  ➡️  Cube wins! 🧊
#
# Why? If one picture is blurry and the Detective guesses wrong,
# the other two pictures can outvote it.

# ♻️ Tie-breaker rule (S3-B): If all 3 votes are different, nobody wins,
#    so the shape goes to Recycle for another try!


# ----- 🗳️ Count the Votes -----
# Give it a list of guesses, like ["cube", "cube", "sphere"].
# It gives back the winning shape, or "recycle" if nobody wins.
def count_votes(votes):
    # Step 1: Make a tally chart, like tally marks on a whiteboard.
    #         Example: {"cube": 2, "sphere": 1}
    tally = {}
    for vote in votes:
        if vote in tally:
            tally[vote] = tally[vote] + 1
        else:
            tally[vote] = 1

    # Step 2: Find the shape with the most votes.
    winner = ""
    most_votes = 0
    for shape in tally:
        if tally[shape] > most_votes:
            winner = shape
            most_votes = tally[shape]

    # Step 3: To win, a shape needs MORE than half the votes.
    #         With 3 votes, that means at least 2 votes.
    if most_votes > len(votes) / 2:
        return winner
    else:
        return "recycle"  # A tie! Nobody wins, so try again.


# ----- 🧪 Test Button -----
# This part only runs when you run voter.py by itself.
# When the Boss (main.py) uses the Voter, it skips this part.
if __name__ == "__main__":
    tests = [
        ["cube", "cube", "sphere"],
        ["pyramid", "pyramid", "pyramid"],
        ["sphere", "cube", "sphere"],
        ["sphere", "pyramid", "cube"],
    ]
    for votes in tests:
        print(f"🗳️ Votes: {votes}  ➡️  Winner: {count_votes(votes)}")
