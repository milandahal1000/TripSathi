// Run createTripSurvey in a standalone Google Apps Script project.
function createTripSurvey() {
  return draft_("intake", "TripSathi study · Your trip in Nepal", function (form) {
    form.setDescription(
      "Milan Dahal is studying how well TripSathi recommends places for a trip in Nepal " +
      "for his BIT final-year project. Taking part is voluntary. If you agree, describe " +
      "one trip you would like to take. You will then be invited to rate a short list of " +
      "places for that trip. You may skip any destination or stop at any time. Results " +
      "will be reported in aggregate. Keep the random study code the researcher gave " +
      "you. You can use it to ask the researcher who invited you to withdraw your response. " +
      "Please leave your name and contact details out of your answers."
    );
    const consent = form.addMultipleChoiceItem()
      .setTitle("Do you agree to take part in this study?").setRequired(true);
    const trip = form.addPageBreakItem().setTitle("The trip you have in mind")
      .setHelpText(tripInstructions_());
    consent.setChoices([
      consent.createChoice("Yes, I agree to take part", trip),
      consent.createChoice("No, I decline", FormApp.PageNavigationType.SUBMIT)
    ]);
    const code = "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$";
    textQuestion_(form, "What anonymous study code did the researcher give you?",
      "Copy the full code, including the dashes.", code);
    form.addListItem().setTitle("In which month would you like to take this trip?")
      .setChoiceValues(["January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"]).setRequired(true);
    textQuestion_(form, "How many days would you spend on this trip?",
      "Enter the total number of days as a whole number, for example 3.", "^[1-9][0-9]{0,4}$");
    const npr = "^[0-9]{1,10}([.][0-9]{1,2})?$";
    textQuestion_(form, "What is the lower end of your budget for the whole trip, in NPR?",
      "Think about your own total cost for all days. Enter 0 if you have no minimum. Use digits without commas.", npr);
    textQuestion_(form, "What is the most you would spend on the whole trip, in NPR?",
      "Include transport, stays, food and fees for yourself. Enter an amount at least as high as your lower budget.", npr);
    form.addTextItem().setTitle("What would you most like to do or see on this trip?")
      .setHelpText("Write interests separated by commas, such as trekking, wildlife or cultural. " +
        "You may repeat an interest to give it extra weight. Leave blank if you have no preference.")
      .setRequired(false);
    form.setConfirmationMessage("Thank you for considering the study. If you took part, keep your study code for the destination ratings or a withdrawal request.");
  });
}

function tripInstructions_() {
  return [
    "We’re studying how well TripSathi’s suggestions match your travel plans. Think of one trip you’d like to take in Nepal. You can rate the suggested places in a follow-up survey. Use your own plans for each answer. The examples below show how to enter them.",
    "• Study code — Paste the full code from your invitation, including the dashes. If you didn’t receive a code, ask the person who sent you this form.",
    "• Month and days — For a three-day trip in April, choose April and enter 3.",
    "• Budget — Estimate your own costs for the whole trip, including travel, food, accommodation and fees. For a range of NPR 15,000 to 25,000, enter 15000 in the first box and 25000 in the second. Enter 0 in the first box if you have no minimum.",
    "• Interests (optional) — Separate your interests with commas, for example trekking, nature, wildlife. Leave this blank if you have no preference."
  ].join("\n\n");
}

function textQuestion_(form, title, help, pattern) {
  form.addTextItem().setTitle(title).setHelpText(help).setRequired(true)
    .setValidation(FormApp.createTextValidation().requireTextMatchesPattern(pattern)
      .setHelpText(help).build());
}

// Called by the private rating script generated from one traveler's sheet.csv.
function ratingDraft_(code, places) {
  if (!places.length) throw new Error("Empty pool. Retain the packet locally; no ratings are needed.");
  return draft_("ratings-" + code, "TripSathi study · Destination fit · " + code, function (form) {
    form.setDescription("Think about the trip you described in Part 1. Rate each place from " +
      "0 (no fit) to 5 (excellent fit). If you are unsure or prefer to skip a place, " +
      "leave it blank. The cost shown is an estimate for your whole trip. " +
      "You can ask the researcher to withdraw your responses using your study code.");
    for (const place of places) {
      form.addScaleItem().setTitle(place.name + " (" + place.destination_id + ")")
        .setHelpText("How well does this destination fit the trip you described?\n" +
          "Interests: " + (place.tags || "None listed") + "\nEstimated trip cost: NPR " + place.estimated_trip_npr)
        .setBounds(0, 5).setLabels("No fit", "Excellent fit").setRequired(false);
    }
    form.setConfirmationMessage("Thank you for rating how these destinations fit your trip.");
  });
}

function draft_(key, title, addQuestions) {
  const saved = PropertiesService.getScriptProperties();
  let form;
  if (saved.getProperty(key)) {
    form = FormApp.openById(saved.getProperty(key));
  } else {
    form = FormApp.create(title, false);
    form.setCollectEmail(false).setLimitOneResponsePerUser(false)
      .setPublishingSummary(false).setShuffleQuestions(false).setShowLinkToRespondAgain(false);
    addQuestions(form);
    saved.setProperty(key, form.getId());
  }
  console.log(form.getEditUrl());
  return form.getEditUrl();
}
