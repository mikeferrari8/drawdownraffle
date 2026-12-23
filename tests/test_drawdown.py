import unittest
from unittest.mock import patch

import drawdown


class RaffleSetupValidationTests(unittest.TestCase):
    def setUp(self):
        self.original_ticket_numbers = drawdown.ticket_numbers
        self.original_drawn_numbers = drawdown.drawn_numbers
        self.original_draw_index = drawdown.current_draw_index
        self.original_draw_interval = drawdown.draw_interval
        self.original_raffle_details = drawdown.raffle_details.copy()
        self.original_testing = drawdown.app.config["TESTING"]

        drawdown.ticket_numbers = []
        drawdown.drawn_numbers = []
        drawdown.current_draw_index = -1
        drawdown.draw_interval = 15
        drawdown.raffle_details = {
            "start_ticket": None,
            "end_ticket": None,
            "ticket_price": None,
            "winning_amount": None,
            "winner": None,
        }
        drawdown.app.config["TESTING"] = True
        self.client = drawdown.app.test_client()

    def tearDown(self):
        drawdown.ticket_numbers = self.original_ticket_numbers
        drawdown.drawn_numbers = self.original_drawn_numbers
        drawdown.current_draw_index = self.original_draw_index
        drawdown.draw_interval = self.original_draw_interval
        drawdown.raffle_details = self.original_raffle_details
        drawdown.app.config["TESTING"] = self.original_testing

    def test_invalid_submissions_show_errors_without_starting_raffle(self):
        valid_form = {
            "start_ticket": "1",
            "end_ticket": "10",
            "ticket_price": "5.00",
            "draw_interval": "15",
        }
        invalid_forms = [
            ({**valid_form, "end_ticket": "0"}, "End ticket number"),
            ({**valid_form, "ticket_price": "0"}, "Ticket price"),
            ({**valid_form, "ticket_price": "NaN"}, "Ticket price"),
            ({**valid_form, "draw_interval": "0"}, "Draw interval"),
            ({**valid_form, "start_ticket": "not-a-number"}, "Enter whole numbers"),
            ({key: value for key, value in valid_form.items() if key != "start_ticket"}, "Enter whole numbers"),
            ({**valid_form, "end_ticket": "9" * 400}, "amount that is too large"),
        ]

        with patch.object(drawdown, "start_draws") as start_draws:
            for form, expected_error in invalid_forms:
                with self.subTest(form=form):
                    response = self.client.post("/", data=form)

                    self.assertEqual(response.status_code, 400)
                    self.assertIn(expected_error, response.get_data(as_text=True))

            start_draws.assert_not_called()

        self.assertEqual(drawdown.ticket_numbers, [])
        self.assertEqual(drawdown.drawn_numbers, [])
        self.assertEqual(drawdown.raffle_details["winner"], None)

    def test_valid_submission_still_starts_raffle(self):
        form = {
            "start_ticket": "1",
            "end_ticket": "2",
            "ticket_price": "10.00",
            "draw_interval": "5",
        }

        with patch.object(drawdown, "start_draws") as start_draws:
            response = self.client.post("/", data=form)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/raffle")
        self.assertEqual(drawdown.ticket_numbers, [1, 2])
        self.assertEqual(drawdown.draw_interval, 5)
        self.assertEqual(drawdown.raffle_details["winning_amount"], 13)
        start_draws.assert_called_once()


if __name__ == "__main__":
    unittest.main()
