export const catalogTags = [
  "adventure",
  "cultural",
  "hidden gem",
  "nature",
  "religious",
  "trekking",
  "wildlife",
];

export function destinationPhoto(destination) {
  const name = destination.name_en.toLowerCase();
  if (name.includes("pokhara") || name.includes("phewa")) {
    return {
      src: "/images/stitch/pokhara-phewa.jpg",
      alt: "Phewa Lake in Pokhara, Nepal",
    };
  }
  if (name.includes("rara lake")) {
    return {
      src: "/images/stitch/rara-lake.jpg",
      alt: "Deep blue Rara Lake surrounded by pine forests in Karnali Province",
    };
  }
  if (name.includes("lumbini")) {
    return { src: "/images/stitch/lumbini.jpg", alt: "Maya Devi Temple in Lumbini" };
  }
  if (name.includes("kathmandu durbar square")) {
    return {
      src: "/images/stitch/kathmandu-durbar-square.jpg",
      alt: "Kathmandu Durbar Square heritage temples",
    };
  }
  if (name.includes("chitwan national park")) {
    return {
      src: "/images/stitch/chitwan-national-park.jpg",
      alt: "Chitwan National Park grasslands",
    };
  }
  if (name.includes("bandipur")) {
    return {
      src: "/images/stitch/bandipur-village.jpg",
      alt: "Bandipur hilltop heritage village in Nepal",
    };
  }
  if (name.includes("ilam") && (name.includes("tea") || name.includes("garden"))) {
    return {
      src: "/images/stitch/ilam-tea-gardens.jpg",
      alt: "Green terraced tea gardens in Ilam, Nepal",
    };
  }
  return null;
}
